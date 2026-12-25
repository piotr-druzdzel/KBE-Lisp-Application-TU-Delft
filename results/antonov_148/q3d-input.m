%% Aerodynamic solver setting

kink_perc= 0.25; % Calculated from the drawing

% Wing planform geometry 
%                 x                       y                 z    		chord(m)               twist angle (deg) 
AC.Wing.Geom = [0              0        0    7.0               0; 
                2.538252326010198              3.5897217491881928        -0.5045024909802373    4.461747673989802               0;  % at the beginning obtained from linear interpolation - then becomes a variable, one centimeter added at the trailing edge to avoid 0 value for the EMWET
                10.153009304040792               14.358886996752771        -2.018009963920949    1.05               0];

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
AC.Aero.Re    = 2.3166698359227702E+7;   % reynolds number (bqased on mean aerodynamic chord)
AC.Aero.M     = 0.75;   % flight Mach number 
AC.Aero.CL    = 0.4651223560798645;   % lift coefficient - comment this line to run the code for given alpha%

%% 

Res = Q3D_solver(AC);