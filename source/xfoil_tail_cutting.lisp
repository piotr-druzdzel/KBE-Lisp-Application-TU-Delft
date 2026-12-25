
;The section of the horizontal tail or the V-tail for XFOIL, see panel_section.lisp:

(define-object cutting-tail-x-foil (panel-section)

:input-slots
(

tail-root-center

tail-c-root
tail-c-tip 

tail-sweep 
tail-semi-span
tail-dihedral
tail-thickness

xfoil-tail-spanwisely

loft-tail

;1 - perpendicular to the leading edge, 0 - along the flow:
(flow_deflection_factor_Tail 1)

)

	:computed-slots
(

;leading edge, root profile:
	(Pt_LE_xfoil_T_0 (translate (the tail-root-center)
						:front (/ (the tail-c-root) 2)
					 )
	)

;the right half of the tail, inclined by its dihedral, and the vector perpendicular to it - the section plane is turned around it:
	(tail_vector 		(rotate-vector-d (the (face-normal-vector :right)) (the tail-dihedral) (the (face-normal-vector :front))))
	(rotation_vector_T 	(rotate-vector-d (the (face-normal-vector :top))   (the tail-dihedral) (the (face-normal-vector :front))))

;somewhere down the span <- where exactly - depends directly on the user: see xfoil-spanwisely variable:
 	(Point_front_xfoil_T_0 (the section-leading-edge)) 

;for the panel-section:
	(root-leading-edge 	(the Pt_LE_xfoil_T_0))
	(spanwise-vector 	(the tail_vector))
	(top-vector 		(the rotation_vector_T))
	(root-chord 		(the tail-c-root))
	(leading-edge-sweep (the tail-sweep))
	(section-position 	(* (the xfoil-tail-spanwisely) (the tail-semi-span)))
	(section-curve 		(the planar-section-curve-for-tail))
	(deflection-factor 	(the flow_deflection_factor_Tail))

;points obtained from the resulting intersection:	
	(xfoil_tail_3D_points (the section-points))
	
;end of computed-slots:	
)	

	
	:objects
(
;intersection:
	(planar-section-curve-for-tail
	
			:type 'planar-section-curve
  
			:surface  (the loft-tail)
						 
            :plane-normal (the section-normal)
										
            :plane-point (the Point_front_xfoil_T_0)													;leading edge - depending on the "xfoil-spanwisely" 
						 
            :3d-approximation-tolerance (the section-tolerance)
						 
            :display-controls (list :color :purple 
									:line-thickness 1.5)
	) 
)


;end of define-object:
)
