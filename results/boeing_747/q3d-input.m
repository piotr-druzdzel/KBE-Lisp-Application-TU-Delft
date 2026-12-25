%% Aerodynamic solver setting

kink_perc= 0.25; % Calculated from the drawing

% Wing planform geometry 
%                 x                       y                 z    		chord(m)               twist angle (deg) 
AC.Wing.Geom = [0              0        0    16               0; 
                5.6891862479538915              8.04592805852526        1.1307814453005316    10.310813752046109               0;  % at the beginning obtained from linear interpolation - then becomes a variable, one centimeter added at the trailing edge to avoid 0 value for the EMWET
                22.756744991815566               32.18371223410104        4.523125781202126    2.4               0];

% Wing incidence angle (degree)
AC.Wing.inc  = 3;   
                  
% Airfoil coefficients input matrix
%                  | ->                    upper curve coeff.                <-|   | ->                    lower curve coeff.                    <-| 
AC.Wing.Airfoils   = [0.11500187015907223 0.17892272375340143  0.0813849226336654   0.22534360507398254  0.11428812114785279  0.16106945960520835           -0.05451630898125906   -0.08489085511110976  0.01203085188512242   -0.09666730953348374  0.05777817133344624   -0.010242000234387358;
                      0.11500187015907223 0.17892272375340143  0.0813849226336654   0.22534360507398254  0.11428812114785279  0.16106945960520835           -0.05451630898125906   -0.08489085511110976  0.01203085188512242   -0.09666730953348374  0.05777817133344624   -0.010242000234387358;
                      0.11500187015907223 0.17892272375340143  0.0813849226336654   0.22534360507398254  0.11428812114785279  0.16106945960520835           -0.05451630898125906   -0.08489085511110976  0.01203085188512242   -0.09666730953348374  0.05777817133344624   -0.010242000234387358];
                       
AC.Wing.eta = [0;kink_perc;1];  % Spanwise location of the airfoil sections

AC.Visc  = 0; % 1 for viscous analysis and 0 for inviscid
    
% Flight Condition
AC.Aero.V     = 250.7859711487068;   % flight speed (m/s)
AC.Aero.rho   = 0.22676941322409905;   % air density  (kg/m3)
AC.Aero.alt   = 14000;   % flight altitude (m)
AC.Aero.Re    = 3.8807988235260166E+7;   % reynolds number (bqased on mean aerodynamic chord)
AC.Aero.M     = 0.85;   % flight Mach number 
AC.Aero.CL    = 0.8937873742116453;   % lift coefficient - comment this line to run the code for given alpha%

%% 

Res = Q3D_solver(AC);