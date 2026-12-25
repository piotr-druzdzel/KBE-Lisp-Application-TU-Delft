
;The common part of the objects that cut a section out of the wing, the tail and the fin for XFOIL.
;
;The section starts at the leading edge, at the chosen fraction of the span, and its plane stands
;perpendicularly on the surface. On a swept surface only the flow perpendicular to the leading edge
;makes lift (simple sweep theory), so this is where the plane is turned to.
;
;The objects that mix this in give the position and the directions of the surface and cut the curve.

(define-object panel-section (base-object)

:input-slots
(
	root-leading-edge		;the leading edge of the root section
	spanwise-vector			;unit vector along the surface, from the root to the tip
	top-vector				;unit vector perpendicular to the surface, to the upper side of its profile
	
	root-chord
	leading-edge-sweep		;[deg]
	
	section-position		;where the section starts, measured along the surface from the root [m]
	(panel-position 0)		;where the panel that is cut starts [m]
	
	section-curve			;the curve that is cut out of the panel
	
;1 - the section is perpendicular to the leading edge, 0 - it lies along the flow:
	(deflection-factor 1)
	
;from the trailing edge to the leading edge, and the same number back on the other side:
	(intervals-per-side 75)
	
;how far the curve may be from the exact section [m]. The nose is small, so the default of the geometry kernel is too coarse:
	(section-tolerance (* 0.000001 (the root-chord)))
)

:computed-slots
(
	(section-leading-edge (translate-along-vector
								(translate-along-vector (the root-leading-edge) (the spanwise-vector) (the section-position))
								(the (face-normal-vector :rear))
								(* (the section-position) (tan (* (/ pi 180) (the leading-edge-sweep))))
						  )
	)

;The section runs from the leading edge to the rear and towards the root. Close to the root (or to the kink of
;the wing) it would leave the panel before it reaches the trailing edge, there the angle is made smaller:
	(section-angle (min (* (the deflection-factor) (/ pi 180) (the leading-edge-sweep))
						(* 0.98 (atan (- (the section-position) (the panel-position))
									  (- (the root-chord) (* (the section-position) (tan (* (/ pi 180) (the leading-edge-sweep)))))))
				   )
	)

;the normal of the plane and the direction of the chord in the plane:
	(section-normal (rotate-vector (the spanwise-vector) (the section-angle) (the top-vector)))
	(chordwise-vector (rotate-vector (the (face-normal-vector :rear)) (the section-angle) (the top-vector)))

;The curve starts at the trailing edge, runs over one side to the leading edge and returns on the other side.
;The points on it lie closer together at both edges:
	(leading-edge-parameter (get-parameter-of (the section-curve (dropped-point (the section-leading-edge)))))
	
	(section-parameters (append (the (parameters-between (the section-curve u1) (the leading-edge-parameter)))
								(rest (the (parameters-between (the leading-edge-parameter) (the section-curve u2))))))
								
	(section-3D-points (mapcar #'(lambda (parameter) (the section-curve (point parameter))) (the section-parameters)))

;The section as XFOIL needs it - two-dimensional: x along the chord, y to the upper side, the leading edge
;at the origin, everything divided by the chord:
	(section-chord (dot-vectors (subtract-vectors (first (the section-3D-points)) (the section-leading-edge)) 
								(the chordwise-vector)))
	
	(section-points (mapcar #'(lambda (point)
									(let ((from-leading-edge (subtract-vectors point (the section-leading-edge))))
										(make-point (/ (dot-vectors from-leading-edge (the chordwise-vector)) (the section-chord))
													(/ (dot-vectors from-leading-edge (the top-vector)) (the section-chord))
													0)
									)
							  )
							  (the section-3D-points)
					)
	)
	
	(section-relative-thickness (- (get-y (most 'get-y (the section-points)))
								   (get-y (least 'get-y (the section-points)))))
)

:functions
(
	(parameters-between (start end)
		(mapcar #'(lambda (index) (+ start (* (- end start) (/ (- 1 (cos (* pi (/ index (the intervals-per-side))))) 2))))
				(list-of-numbers 0 (the intervals-per-side)))
	)
)

;end of define-object:
)
