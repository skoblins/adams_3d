include <reed/pipe.scad>
include <variants-pipe-minor.scad>
//include <variants-pipe-major.scad>
include <variants-reed-pipe.scad>
include <BOSL2/std.scad>

$fn=600;

release_version = [0, 0, 0];

module release_label() {
    assert(is_string(variants_pipe_label) && len(variants_pipe_label) > 0,
           "the pipe preset must define variants_pipe_label");
    assert(len(release_version) == 3 &&
           min([for (n = release_version) is_num(n) && n >= 0 && floor(n) == n ? 1 : 0]) == 1,
           "release_version must contain non-negative MAJOR, MINOR and PATCH integers");
    z = 10;
    radius = variants_pipe_in_d / 2 + variants_pipe_thickness_bottom
             + (variants_pipe_thickness_top - variants_pipe_thickness_bottom) * z / variants_pipe_len;
    slope = atan((variants_pipe_thickness_bottom - variants_pipe_thickness_top) / variants_pipe_len);
    label = str(variants_pipe_label, ", v", release_version[0], ".", release_version[1], ".", release_version[2]);
    translate([0, radius + 0.1, z])
        rotate([slope, 0, 0])
            multmatrix([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0], [0, 0, 0, 1]])
                translate([0, 0, -1])
                    linear_extrude(height=1)
                        text(label, size=4, font="DejaVu Sans:style=Bold", valign="center");
}

module my_pipe(){
    difference() {
        pipe(l=variants_pipe_len,
            d_in=variants_pipe_in_d,
            reed_d_in=variants_reed_pipe_in_diameter,
            thickness_bottom=variants_pipe_thickness_bottom,
            thickness_top=variants_pipe_thickness_top,
            holes=variants_pipe_holes
        );
        release_label();
    }
}

module cutting_operator(where_coeff, connector_len, thickness) {
    translate([0,0,variants_pipe_len * where_coeff]) {
        union() {
            // connector
            base_pipe(l = connector_len, d = variants_pipe_in_d + thickness, thickness_bottom = variants_pipe_thickness_bottom, thickness_top = variants_pipe_thickness_bottom);
            // the upper rest
            translate([0,0,connector_len - eps/2]) base_pipe(l = variants_pipe_len, d = variants_pipe_in_d-eps, thickness_bottom = variants_pipe_thickness_bottom + 10, thickness_top = variants_pipe_thickness_bottom + 10);
        }
    }
}

// first / bottom half of the pipe

where_cut = 0.57;
my_connector_len = 18;

select = 2;

if(select == 0 || select == 2){
difference() {
    my_pipe();
    cutting_operator(where_coeff = where_cut, connector_len = my_connector_len, thickness = 4);
}
}

if(select == 1 || select == 2) {
// second / upper half of the pipe
up(my_connector_len*1.5) intersection() {
    my_pipe();
    cutting_operator(where_coeff = where_cut, connector_len = my_connector_len + 0.4, thickness = 4 + 0.1);
}
}
//support_struct();
// rotate([0,0,90]) support_struct();
// rotate([0,0,180]) support_struct();
// rotate([0,0,270]) support_struct();

if(select == 3) {
translate([0, 0, -40]) rotate([180, 0, -90]) horn();
}

if(select == 4){
difference() {
    my_pipe();
    cutting_operator(where_coeff = where_cut, connector_len = my_connector_len, thickness = 4);
}
up(my_connector_len*1.5) intersection() {
    my_pipe();
    cutting_operator(where_coeff = where_cut, connector_len = my_connector_len, thickness = 4 + 0.1);
}
translate([0, 0, -40]) rotate([180, 0, -90]) horn();
}
