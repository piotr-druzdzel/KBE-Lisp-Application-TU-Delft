%% Aerodynamic solver setting

kink_perc= 0.25; % Calculated from the drawing

% Wing planform geometry 
%                 x                       y                 z    		chord(m)               twist angle (deg) 
AC.Wing.Geom = [0              0        0    3.0               0; 
                1.0503113073145647              1.4942920471376184        0.13073361412148726    1.9496886926854353               0;  % at the beginning obtained from linear interpolation - then becomes a variable, one centimeter added at the trailing edge to avoid 0 value for the EMWET
                4.201245229258259               5.977168188550474        0.522934456485949    0.30000000000000004               0];

% Wing incidence angle (degree)
AC.Wing.inc  = 3;   
                  
% Airfoil coefficients input matrix
%                  | ->                    upper curve coeff.                <-|   | ->                    lower curve coeff.                    <-| 
AC.Wing.Airfoils   = [0.07666791343938148 0.11928181583560094  0.05425661508911027   0.1502290700493217  0.0761920807652352  0.10737963973680556           -0.03634420598750604   -0.05659390340740651  0.008020567923414946   -0.06444487302232249  0.03851878088896416   -0.006828000156258239;
                      0.07666791343938148 0.11928181583560094  0.05425661508911027   0.1502290700493217  0.0761920807652352  0.10737963973680556           -0.03634420598750604   -0.05659390340740651  0.008020567923414946   -0.06444487302232249  0.03851878088896416   -0.006828000156258239;
                      0.07666791343938148 0.11928181583560094  0.05425661508911027   0.1502290700493217  0.0761920807652352  0.10737963973680556           -0.03634420598750604   -0.05659390340740651  0.008020567923414946   -0.06444487302232249  0.03851878088896416   -0.006828000156258239];
                       
AC.Wing.eta = [0;kink_perc;1];  % Spanwise location of the airfoil sections

AC.Visc  = 0; % 1 for viscous analysis and 0 for inviscid
    
% Flight Condition
AC.Aero.V     = 221.28173924885897;   % flight speed (m/s)
AC.Aero.rho   = 0.3526813434641519;   % air density  (kg/m3)
AC.Aero.alt   = 11200;   % flight altitude (m)
AC.Aero.Re    = 1.0035421732879614E+7;   % reynolds number (bqased on mean aerodynamic chord)
AC.Aero.M     = 0.75;   % flight Mach number 
AC.Aero.CL    = 0.17620225353132168;   % lift coefficient - comment this line to run the code for given alpha%

%% 

Res = Q3D_solver(AC);