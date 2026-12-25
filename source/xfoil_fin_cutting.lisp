
;The section of the fin for XFOIL, see panel_section.lisp:

(define-object cutting-fin-x-foil (panel-section)

:input-slots
(

fin-root-center

fin-c-root
fin-c-tip 

fin-sweep 
fin-span

fin-thickness

xfoil-fin-spanwisely

loft-fin
  
fuselage_radius
tail-type
tail-semi-span
tail-dihedral
tail-sweep

;1 - perpendicular to the leading edge, 0 - along the flow:
(flow_deflection_factor_Fin 1)

)

	:computed-slots
(

;leading edge, root profile. The C-tail and the H-tail have fins at the tips of the tail, one of them
;is analysed - the one that is passed as loft-fin (number 1, see H_and_C-tail in tails.lisp):
	(Pt_LE_xfoil_F_0 (translate (the fin-root-center)
						:front (/ (the fin-c-root) 2)
						:right (if (the fins-at-the-tips?) (* (the tail-semi-span) (cos (* (/ pi 180) (the tail-dihedral)))) 0)
						:top   (if (the fins-at-the-tips?) (* (the tail-semi-span) (sin (* (/ pi 180) (the tail-dihedral)))) 0)
					 )
	)
	(fins-at-the-tips? (member (the tail-type) '(4 5)))

;the vector perpendicular to the fin - the section plane is turned around it:
	(rotation_vector_F (the (face-normal-vector :left)))

;somewhere down the span <- where exactly - depends directly on the user: see xfoil-spanwisely variable:
	(Point_front_xfoil_F_0 (the section-leading-edge))	
  
;for the panel-section:
	(root-leading-edge 	(the Pt_LE_xfoil_F_0))
	(spanwise-vector 	(the (face-normal-vector :top)))
	(top-vector 		(the rotation_vector_F))
	(root-chord 		(the fin-c-root))
	(leading-edge-sweep (the fin-sweep))
	(section-position 	(* (the xfoil-fin-spanwisely) (the fin-span)))
	(section-curve 		(the planar-section-curve-for-fin))
	(deflection-factor 	(the flow_deflection_factor_Fin))

;points obtained from the resulting intersection:	
	(xfoil_fin_3D_points (the section-points))
	
;end of computed-slots:	
)	

	
	:objects
(
;intersection:
	(planar-section-curve-for-fin
	
			:type 'planar-section-curve
  
			:surface  (the loft-fin)
						 
            :plane-normal (the section-normal)
										
            :plane-point (the Point_front_xfoil_F_0)													;leading edge - depending on the "xfoil-spanwisely" 
						 
            :3d-approximation-tolerance (the section-tolerance)
						 
            :display-controls (list :color :purple 
									:line-thickness 1.5)
	) 
)


;end of define-object:
)
