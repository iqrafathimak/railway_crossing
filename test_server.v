// Testbench for server communication
// This will be called by Python server

module test_server;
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
    
    // Clock generator
    always #10 clk = ~clk;
    
    // Read test vectors from file (will be created by Python)
    initial begin
        $dumpfile("server_test.vcd");
        $dumpvars(0, test_server);
        
        // Initialize
        clk = 0;
        reset_n = 0;
        sensor_approach = 0;
        sensor_exit = 0;
        emergency_btn = 0;
        maintenance_mode = 0;
        
        // Apply reset
        #20 reset_n = 1;
        
        // Keep simulation running - Python will control inputs
        #1000000 $finish;
    end
    
    // Monitor outputs and write to file for Python to read
    integer output_file;
    initial begin
        output_file = $fopen("verilog_output.txt", "w");
        forever begin
            @(posedge clk);
            if (reset_n) begin
                $fdisplay(output_file, "%d %d %d %d %d", 
                         system_state, countdown_val, 
                         traffic_lights, alarm_pattern, barrier_motor);
                $fflush(output_file);
            end
        end
    end
    
endmodule