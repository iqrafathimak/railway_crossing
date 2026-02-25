module test_core;
    reg clk;
    reg reset_n;
    reg sensor_approach;
    reg sensor_exit;
    reg emergency_btn;
    reg maintenance_mode;
    
    wire barrier_motor;
    wire [2:0] traffic_lights;
    wire [1:0] alarm_pattern;
    wire [3:0] countdown_val;
    wire barrier_fault;
    wire [2:0] system_state;
    
    railway_core dut (
        .clk(clk),
        .reset_n(reset_n),
        .sensor_approach(sensor_approach),
        .sensor_exit(sensor_exit),
        .emergency_btn(emergency_btn),
        .maintenance_mode(maintenance_mode),
        .barrier_motor(barrier_motor),
        .traffic_lights(traffic_lights),
        .alarm_pattern(alarm_pattern),
        .countdown_val(countdown_val),
        .barrier_fault(barrier_fault),
        .system_state(system_state)
    );
    
    always #5 clk = ~clk;
    
    initial begin
        clk = 0;
        reset_n = 0;
        sensor_approach = 0;
        sensor_exit = 0;
        emergency_btn = 0;
        maintenance_mode = 0;
        
        #10 reset_n = 1;
        
        $display("Time | State | Barrier | Lights | Alarm | Count");
        $display("-----------------------------------------------");
        
        #20 sensor_approach = 1;
        #100 sensor_approach = 0;
        #300 sensor_exit = 1;
        #100 sensor_exit = 0;
        
        #200 emergency_btn = 1;
        #50 emergency_btn = 0;
        
        #200 maintenance_mode = 1;
        #100 maintenance_mode = 0;
        
        #100 $finish;
    end
    
    always @(posedge clk) begin
        if (reset_n) begin
            $display("%4d |   %d   |    %b    |   %b   |  %b   |  %1d  ",
                    $time, system_state, barrier_motor, 
                    traffic_lights, alarm_pattern, countdown_val);
        end
    end
    
endmodule