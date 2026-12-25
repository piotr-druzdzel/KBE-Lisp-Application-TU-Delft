;The arm of the horizontal tail: the distance between the quarter-chord points of the mean aerodynamic
;chords (MAC) of the wing and of the tail, on the geometry that airplane.lisp draws (see tail-root-center).
;The arm depends on the size of the tail and the size of the tail on the arm, therefore both are iterated.

(defun l-h-function
( 
	tailsweep 
	fuselagecylinderlength 	;fuselage cylinder length
	fuselageaftconelength	;fuselage aft cone length
	
	totalwingsurface		;total wing surface
	totalspan
	cMAC 
	
	tailar 
	tailtaper 
	
	Vh 
	Vv						;for the V-tail, which has to provide the vertical area as well
	
	enginespodded0mounted1
	tailtype
	
;the fin carries the T-tail and the cruciform tail, its geometry is used for these two only:
	finsweep
	finspan
	fincroot
	finstagger				;how far the fin is moved forward [m]
	
	cruciform				;for the cruciform only: the height of the tail as a fraction of the fin span
)


(let 
	(
		(discrepancy					10) 
		(MAC_HT_distance_from_center 	10)
		(MAC_HT							10) 
		(tail-c-root					10)
		
		(fuselage-end 		(+ (* 0.50 fuselagecylinderlength) fuselageaftconelength))
		
;the quarter-chord point of the wing's MAC, see wing_position in airplane.lisp:
		(wing-quarter-MAC 	(ecase enginespodded0mounted1
								(0 0)
								(1 (* 0.10 fuselagecylinderlength))
							)
		)
		
		leading-edge l-h S-h S-v tail-area tail-semi-span tail-c-tip previous-distance
	)

(loop while (> discrepancy 0.0001) do

;the leading edge of the root section lies half a root chord in front of tail-root-center:
	(setq leading-edge
		(ecase tailtype
		
;conventional, V-tail, C-tail and H-tail - on the aft cone:
			((0 3 4 5)	(- fuselage-end (* 1.5 tail-c-root)))
			
;T-tail - at 90 % of the height of the fin:
			(1	(+ fuselage-end (- finstagger) (* -0.90 fincroot) (* 0.90 finspan (tan (* (/ pi 180) finsweep))) (* -0.5 tail-c-root)))
			
;cruciform - at the given height of the fin:
			(2	(+ fuselage-end (- finstagger) (* -0.85 fincroot) (* cruciform finspan (tan (* (/ pi 180) finsweep))) (* -0.5 tail-c-root)))
		)
	)

	(setq l-h (+ leading-edge
				 (* (tan (* (/ pi 180) tailsweep)) MAC_HT_distance_from_center)
				 (* 0.25 MAC_HT)
				 (- wing-quarter-MAC)
			  )
	)

	(setq S-h (/ (* Vh totalwingsurface cMAC) l-h))
	
;a V-tail provides both areas with one pair of surfaces, see tail_area in airplane.lisp:
	(setq S-v (/ (* Vv totalwingsurface totalspan) l-h))
	(setq tail-area (if (eql tailtype 3)
						(+ S-h S-v)
						S-h
					)
	)

	(setq tail-semi-span (/ (sqrt (* tail-area tailar)) 2))
	(setq tail-c-root (/ tail-area (* tail-semi-span (+ 1 tailtaper))))
	(setq tail-c-tip  (* tail-c-root tailtaper))

	(setq previous-distance MAC_HT_distance_from_center)
	
	(setq MAC_HT_distance_from_center (/ (* 2 tail-semi-span (+ (* 1/2 tail-c-root) tail-c-tip)) 
										 (* 3 (+ tail-c-root tail-c-tip))))

	(setq MAC_HT (- tail-c-root (/ (* 2 (- tail-c-root tail-c-tip) (+ (* 1/2 tail-c-root) tail-c-tip)) 
								   (* 3 (+ tail-c-root tail-c-tip)))))

	(setq discrepancy (abs (/ (- previous-distance MAC_HT_distance_from_center) previous-distance)))

;end of loop:
)

l-h

;end of let:
)

;end of function:
)
