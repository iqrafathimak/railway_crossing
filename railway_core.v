module railway_core(
    input clk,
    input reset_n,
    input sensor_approach,
    input sensor_exit,
    input emergency_btn,
    input maintenance_mode,
    
    // Outputs
    output reg barrier_motor,
    output reg [2:0] traffic_lights,
    output reg [1:0] alarm_pattern,
    output [3:0] countdown_val,
    output reg barrier_fault,
    output [2:0] system_state
);

    // System states
    parameter [2:0] 
        IDLE        = 3'b000,
        WARNING     = 3'b001,
        COUNTDOWN   = 3'b010,
        BARRIER_DN  = 3'b011,
        TRAIN_PASS  = 3'b100,
        BARRIER_UP  = 3'b101,
        EMERGENCY   = 3'b110,
        MAINTENANCE = 3'b111;
    
    reg [2:0] current_state;
    reg [2:0] next_state;
    reg [7:0] counter;
    reg [3:0] countdown_reg;
    reg blink;
    
    // Wire outputs (NOT reg)
    assign system_state = current_state;
    assign countdown_val = countdown_reg;
    
    // Clock and counters
    always @(posedge clk or negedge reset_n) begin
        if (!reset_n) begin
            counter <= 0;
            countdown_reg <= 9;
            blink <= 0;
            current_state <= IDLE;
        end else begin
            counter <= counter + 1;
            current_state <= next_state;
            
            // Blink for lights
            if (counter[3]) blink <= ~blink;
            
            // Countdown logic
            if (current_state == COUNTDOWN) begin
                if (counter[2:0] == 3'b111) begin
                    if (countdown_reg > 0) countdown_reg <= countdown_reg - 1;
                end
            end else begin
                countdown_reg <= 9;
            end
        end
    end
    
    // State machine
    always @(*) begin
        next_state = current_state;
        
        if (emergency_btn) begin
            next_state = EMERGENCY;
        end else if (maintenance_mode) begin
            next_state = MAINTENANCE;
        end else begin
            case(current_state)
                IDLE: if (sensor_approach) next_state = WARNING;
                WARNING: if (!sensor_approach) next_state = COUNTDOWN;
                COUNTDOWN: if (countdown_reg == 0) next_state = BARRIER_DN;
                BARRIER_DN: if (counter[1:0] == 2'b11) next_state = TRAIN_PASS;
                TRAIN_PASS: if (sensor_exit) next_state = BARRIER_UP;
                BARRIER_UP: if (counter[1:0] == 2'b11) next_state = IDLE;
                EMERGENCY: if (!emergency_btn) next_state = IDLE;
                MAINTENANCE: if (!maintenance_mode) next_state = IDLE;
            endcase
        end
    end
    
    // Output logic
    always @(*) begin
        barrier_motor = 0;
        traffic_lights = 3'b100;
        alarm_pattern = 2'b00;
        barrier_fault = 0;
        
        case(current_state)
            IDLE: begin
                barrier_motor = 0;
                traffic_lights = 3'b100;
                alarm_pattern = 2'b00;
            end
            
            WARNING: begin
                barrier_motor = 0;
                traffic_lights = 3'b010;
                alarm_pattern = 2'b01;
            end
            
            COUNTDOWN: begin
                barrier_motor = 0;
                if (blink)
                    traffic_lights = 3'b001;
                else
                    traffic_lights = 3'b000;
                alarm_pattern = 2'b10;
            end
            
            BARRIER_DN: begin
                barrier_motor = 1;
                traffic_lights = 3'b001;
                alarm_pattern = 2'b11;
            end
            
            TRAIN_PASS: begin
                barrier_motor = 1;
                traffic_lights = 3'b001;
                alarm_pattern = 2'b00;
            end
            
            BARRIER_UP: begin
                barrier_motor = 0;
                traffic_lights = 3'b001;
                alarm_pattern = 2'b00;
            end
            
            EMERGENCY: begin
                barrier_motor = 0;
                traffic_lights = 3'b100;
                alarm_pattern = 2'b11;
            end
            
            MAINTENANCE: begin
                barrier_motor = 0;
                traffic_lights = 3'b000;
                alarm_pattern = 2'b00;
            end
        endcase
    end

endmodule