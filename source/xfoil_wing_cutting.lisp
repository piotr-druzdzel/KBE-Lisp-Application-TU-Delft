
;The section of the wing for XFOIL, see panel_section.lisp:

(define-object cutting-wing-x-foil (panel-section)

:input-slots
(
fuselage_radius
wing_position
boolean_top_or_bottom_wing

c-root
c-tip
sweep
semi-span
dihedral

xfoil-spanwisely
thickness
spanwise-position-kink

  loft-outer
  loft-inner

;1 - perpendicular to the leading edge, 0 - along the flow:
(flow_deflection_factor 1)

)

	:computed-slots
(

;leading edge, root profile:
    (Point_LE_0 (make-point 0 																		;spanwisely
							(+  (* -1 (/ (the c-root) 2)) (* -1 (the wing_position)) )				;longitudinally 
							(* -1 (* (the boolean_top_or_bottom_wing) 0.60 (the fuselage_radius)) )	;vertically
				)
	)

;the right wing, inclined by its dihedral, and the vector perpendicular to it - the section plane is turned around it:
	(wing_vector 		(rotate-vector-d (the (face-normal-vector :right)) (the dihedral) (the (face-normal-vector :front))))
	(rotation_vector 	(rotate-vector-d (the (face-normal-vector :top))   (the dihedral) (the (face-normal-vector :front))))

;somewhere down the span <- where exactly - depends directly on the user: see xfoil-spanwisely variable:
 	(Point_front_xfoil_0 (the section-leading-edge)) 

	(outer_panel? (>= (the xfoil-spanwisely) (the spanwise-position-kink)))

;for the panel-section:
	(root-leading-edge 	(the Point_LE_0))
	(spanwise-vector 	(the wing_vector))
	(top-vector 		(the rotation_vector))
	(root-chord 		(the c-root))
	(leading-edge-sweep (the sweep))
	(section-position 	(* (the xfoil-spanwisely) (the semi-span)))
	(panel-position 	(if (the outer_panel?) (* (the spanwise-position-kink) (the semi-span)) 0))
	(section-curve 		(the planar-section-curve-for-wing))
	(deflection-factor 	(the flow_deflection_factor))

;points obtained from the resulting intersection:	
	(xfoil_wing_3D_points (the section-points))
	
;end of computed-slots:	
)	

	
	:objects
(
;intersection:
	(planar-section-curve-for-wing 
	
			:type 'planar-section-curve
  
			:surface  (if (the outer_panel?)
							  (the loft-outer)
							  (the loft-inner)
					  )
						 
            :plane-normal (the section-normal)
										
            :plane-point (the Point_front_xfoil_0 )													;leading edge - depending on the "xfoil-spanwisely" 
						 
            :3d-approximation-tolerance (the section-tolerance)
						 
            :display-controls (list :color :purple 
									:line-thickness 1.5)
	) 
)


;end of define-object:
)
