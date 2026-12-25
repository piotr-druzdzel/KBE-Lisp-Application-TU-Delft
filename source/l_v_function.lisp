;The arm of the vertical tail: the distance between the quarter-chord points of the mean aerodynamic
;chords (MAC) of the wing and of the fin, on the geometry that airplane.lisp draws (see fin-root-center).
;The arm depends on the size of the fin and the size of the fin on the arm, therefore both are iterated.
;A V-tail has no fin: its vertical area acts at the arm of the tail itself, see l-v in airplane.lisp.

(defun l-v-function
(
	fuselagecylinderlength 	;fuselage cylinder length
	fuselageaftconelength	;fuselage aft cone length 
	
	totalwingsurface		;total wing surface
	totalspan 
	
	finar 
	fintaper
	finsweep
	finstagger				;how far the fin is moved forward [m]
	
	Vv
	
	enginespodded0mounted1
	tailtype
	
;the fins of a C-tail and an H-tail stand at the tips of the horizontal tail, its geometry is used for these two only:
	tailsweep
	tailsemispan
	tailcroot
)

(let
	(
		(discrepancy					10)
		(MAC_VT_distance_from_center	10)
		(MAC_VT							10)
		(fin-c-root						10)
		
		(fuselage-end 		(+ (* 0.50 fuselagecylinderlength) fuselageaftconelength))
		
;the quarter-chord point of the wing's MAC, see wing_position in airplane.lisp:
		(wing-quarter-MAC 	(ecase enginespodded0mounted1
								(0 0)
								(1 (* 0.10 fuselagecylinderlength))
							)
		)
		
		leading-edge l-v S-v fin-span fin-c-tip previous-distance
	)

(loop while (> discrepancy 0.0001) do

;the leading edge of the root section lies half a root chord in front of fin-root-center:
	(setq leading-edge
		(ecase tailtype
		
;conventional, T-tail and cruciform - on the aft cone:
			((0 1 2)	(+ fuselage-end (- finstagger) (* -1.25 fin-c-root)))
			
;C-tail and H-tail - at the tips of the horizontal tail:
			((4 5)		(+ fuselage-end (- finstagger) (* -4/3 tailcroot) (* tailsemispan (tan (* (/ pi 180) tailsweep))) (* -0.5 fin-c-root)))
		)
	)

	(setq l-v (+ leading-edge
				 (* (tan (* (/ pi 180) finsweep)) MAC_VT_distance_from_center)
				 (* 0.25 MAC_VT)
				 (- wing-quarter-MAC)
			  )
	)

;the area of one fin, the C-tail has two and the H-tail four:
	(setq S-v (/ (* Vv totalwingsurface totalspan)
				 l-v
				 (ecase tailtype ((0 1 2) 1) (4 2) (5 4))
			  )
	)

	(setq fin-span   (sqrt (* S-v finar)))
	(setq fin-c-root (/ (* 2 S-v) (* fin-span (+ 1 fintaper))))
	(setq fin-c-tip  (* fin-c-root fintaper))

	(setq previous-distance MAC_VT_distance_from_center)
	
	(setq MAC_VT_distance_from_center (/ (* 2 fin-span (+ (* 1/2 fin-c-root) fin-c-tip)) 
										 (* 3 (+ fin-c-root fin-c-tip))))

	(setq MAC_VT (- fin-c-root (/ (* 2 (- fin-c-root fin-c-tip) (+ (* 1/2 fin-c-root) fin-c-tip)) 
								  (* 3 (+ fin-c-root fin-c-tip)))))

	(setq discrepancy (abs (/ (- previous-distance MAC_VT_distance_from_center) previous-distance)))

;end of loop:
)

l-v

;end of let:
)

;end of function:
)
