;; The sizes and the stability values of an aircraft as JSON.

(in-package :gdl-user)

(defparameter *geometry*
  '(fuselage_total_length fuselage_cylinder_length fuselage_aft_cone_length fuselage_radius slenderness_ratio_nose
    total_wing_surface total-span semi-span spanwise-position-kink c-root c-kink c-tip c-MAC MAC_distance_from_root
    sweep dihedral thickness wing_position engine_number engine_length engine_diameter engines_podded_0_mounted_1
    tail-type V-h l-h S-h tail_area total-tail-span tail-semi-span tail-c-root tail-c-tip tail-sweep tail-dihedral
    tail-thickness MAC_HT MAC_HT_distance_from_center tail-root-center
    V-v l-v S-v fin-span fin-c-root fin-c-tip fin-sweep fin-thickness MAC_VT MAC_VT_distance_from_center
    Mach altitude density reynolds C_L W_dg_kg))

(defparameter *analysis*
  '(number_of_fins cl-alpha_wing_rad cl-alpha_tail_rad cl-alpha_wing_plus_fuselage_rad downwash_grad
    wing-sweep_050_deg tail-sweep_025_deg tail-sweep_050_deg l_fn
    X_AC_wing_fuselage X_AC_nacelles X_AC_jet X_AC_normal Xcg-normal AC CG
    ln_2_podded ln_4_podded ln_3rd_podded ln_2_4_mount ln_3rd_mount
    HT_weight_kg VT_weight_kg S_wetted_wing S_wetted_HT S_wetted_VT))

;; Both boundaries of the wake of the stalled wing as points: from the leading edge of the root and of the tip
;; (LE 0, LE 1) and from the trailing edge there (TE 2, TE 4) to the end of the wake (EW). For the wake of the
;; horizontal tail over the fin the root is enough.
(defparameter *wing-wake* '(P_LE_0 P_EW_0 P_TE_2 P_EW_2 P_LE_1 P_EW_1 P_TE_4 P_EW_4))
(defparameter *tail-wake* '(Pt_LE_0 Pt_EW_0 Pt_TE_2 Pt_EW_2))

(defun json-sizing (aircraft)
  (json-object
   (list (list 'geometry (json-slots (the-object aircraft airplane) *geometry*))
         (list 'analysis (json-slots (the-object aircraft computations) *analysis*))
         (list 'wing_wake (json-slots (the-object aircraft airplane wing-wake_demonstration) *wing-wake*))
         (list 'tail_wake (json-slots (the-object aircraft airplane tail-wake_demonstration) *tail-wake*)))))
