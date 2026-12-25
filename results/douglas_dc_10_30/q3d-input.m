%% Aerodynamic solver setting

kink_perc= 0.25; % Calculated from the drawing

% Wing planform geometry 
%                 x                       y                 z    		chord(m)               twist angle (deg) 
AC.Wing.Geom = [0              0        0    12.0               0; 
                4.709712813142463              6.215761846051708        0.6533028954228342    7.290287186857537               0;  % at the beginning obtained from linear interpolation - then becomes a variable, one centimeter added at the trailing edge to avoid 0 value for the EMWET
                18.838851252569853               24.863047384206833        2.6132115816913366    1.7999999999999998               0];

% Wing incidence angle (degree)
AC.Wing.inc  = 3;   
                  
% Airfoil coefficients input matrix
%                  | ->                    upper curve coeff.                <-|   | ->                    lower curve coeff.                    <-| 
AC.Wing.Airfoils   = [0.08944589901261173 0.13916211847486776  0.06329938427062864   0.17526724839087532  0.0888907608927744  0.1252762463596065           -0.04240157365209038   -0.06602622064197426  0.009357329243984103   -0.07518568519270957  0.04493857770379152   -0.007966000182301277;
                      0.08944589901261173 0.13916211847486776  0.06329938427062864   0.17526724839087532  0.0888907608927744  0.1252762463596065           -0.04240157365209038   -0.06602622064197426  0.009357329243984103   -0.07518568519270957  0.04493857770379152   -0.007966000182301277;
                      0.08944589901261173 0.13916211847486776  0.06329938427062864   0.17526724839087532  0.0888907608927744  0.1252762463596065           -0.04240157365209038   -0.06602622064197426  0.009357329243984103   -0.07518568519270957  0.04493857770379152   -0.007966000182301277];
                       
AC.Wing.eta = [0;kink_perc;1];  % Spanwise location of the airfoil sections

AC.Visc  = 0; % 1 for viscous analysis and 0 for inviscid
    
% Flight Condition
AC.Aero.V     = 223.9215780691981;   % flight speed (m/s)
AC.Aero.rho   = 0.4024194020409446;   % air density  (kg/m3)
AC.Aero.alt   = 10200;   % flight altitude (m)
AC.Aero.Re    = 4.388031363510586E+7;   % reynolds number (bqased on mean aerodynamic chord)
AC.Aero.M     = 0.75;   % flight Mach number 
AC.Aero.CL    = 0.8808781583163625;   % lift coefficient - comment this line to run the code for given alpha%

%% 

Res = Q3D_solver(AC);