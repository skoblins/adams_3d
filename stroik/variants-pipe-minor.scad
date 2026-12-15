include <variants-reed-pipe.scad>

variants_pipe_label = "D-round minor";
variants_pipe_len = 200;
variants_pipe_in_d = 8;
variants_pipe_thickness_top = 4;
variants_pipe_thickness_bottom = 8;
variants_pipe_bottom_d = variants_pipe_in_d + 2 * variants_pipe_thickness_bottom;
variants_pipe_plug_in_d = 18;
variants_pipe_plug_out_d = 20;
variants_pipe_plug_stopper_d = 30;
reed_socket_len = variants_reed_pipe_end_length;
pipe_plug_len=25;
horn_plug_len=15;
horn_plug_out_d = 20;
horn_pos = -horn_plug_len;

variants_pipe_holes=[
                        [0.082, 8/variants_reed_pipe_in_diameter], // d
                        [0.273, 8/variants_reed_pipe_in_diameter],  // e
                        [0.400, 6/variants_reed_pipe_in_diameter],  // f
                        [0.483, 6/variants_reed_pipe_in_diameter],  // f#
                        [0.54, 7/variants_reed_pipe_in_diameter], // g
                        [0.69, 7/variants_reed_pipe_in_diameter],  // a
                        [0.786, 6/variants_reed_pipe_in_diameter], // bb / h
                        [0.878, 6/variants_reed_pipe_in_diameter], // c
                        [0.951, 6/variants_reed_pipe_in_diameter],  // d
];

variants_breath_pipe_len = 60;
