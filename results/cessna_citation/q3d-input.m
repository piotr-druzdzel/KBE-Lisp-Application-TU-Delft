%% Aerodynamic solver setting

kink_perc= 0.25; % Calculated from the drawing

% Wing planform geometry 
%                 x                       y                 z    		chord(m)               twist angle (deg) 
AC.Wing.Geom = [0              0        0    3.5               0; 
                1.5071081002055884              1.992389396183491        0.17431148549531633    1.9928918997944116               0;  % at the beginning obtained from linear interpolation - then becomes a variable, one centimeter added at the trailing edge to avoid 0 value for the EMWET
                6.0284324008223535               7.969557584733964        0.6972459419812653    0.35000000000000003               0];

% Wing incidence angle (degree)
AC.Wing.inc  = 3;   
                  
% Airfoil coefficients input matrix
%                  | ->                    upper curve coeff.                <-|   | ->                    lower curve coeff.                    <-| 
AC.Wing.Airfoils   = [0.1314307087532254 0.2044831128610302  0.09301134015276047   0.25753554865598005  0.13061499559754605  0.18407938240595242           -0.062304353121438935   -0.0970181201269826  0.01374954501156848   -0.11047692518112429  0.06603219580965285   -0.011705143125014124;
                      0.1314307087532254 0.2044831128610302  0.09301134015276047   0.25753554865598005  0.13061499559754605  0.18407938240595242           -0.062304353121438935   -0.0970181201269826  0.01374954501156848   -0.11047692518112429  0.06603219580965285   -0.011705143125014124;
                      0.1314307087532254 0.2044831128610302  0.09301134015276047   0.25753554865598005  0.13061499559754605  0.18407938240595242           -0.062304353121438935   -0.0970181201269826  0.01374954501156848   -0.11047692518112429  0.06603219580965285   -0.011705143125014124];
                       
AC.Wing.eta = [0;kink_perc;1];  % Spanwise location of the airfoil sections

AC.Visc  = 0; % 1 for viscous analysis and 0 for inviscid
    
% Flight Condition
AC.Aero.V     = 221.28173924885897;   % flight speed (m/s)
AC.Aero.rho   = 0.3526813434641519;   % air density  (kg/m3)
AC.Aero.alt   = 11200;   % flight altitude (m)
AC.Aero.Re    = 1.0981375316488134E+7;   % reynolds number (bqased on mean aerodynamic chord)
AC.Aero.M     = 0.75;   % flight Mach number 
AC.Aero.CL    = 0.2901492946351449;   % lift coefficient - comment this line to run the code for given alpha%

%% 

Res = Q3D_solver(AC);