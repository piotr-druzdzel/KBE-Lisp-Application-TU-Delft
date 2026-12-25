(in-package :gdl-user)


;;---------------------Attention! Read this first----------------------------------------------------------------------------------------------------------

;; XFOIL is not part of the repository: place xfoil.exe in the folder xfoil/ next to this file
;; (see xfoil/README.md). *xfoil-folder* below points there.

(defparameter *xfoil-folder*  ;; the folder that holds xfoil.exe: xfoil/ next to this file
  (or (probe-file (merge-pathnames "xfoil/" (make-pathname :name nil :type nil :defaults (glisp:source-pathname))))
      (error "The folder xfoil/ was not found next to example_xfoil.lisp. Compile and load the file, do not evaluate it from the editor.")))

;;----------------------------------------------------------------------------------------------------------------------------------------


(define-object example-xfoil (base-object)

;; example class to demonstrate the usage of the xfoil capaility module


:input-slots
(
(xfoil_wing_3D_points nil)
(xfoil_tail_3D_points nil)
(xfoil_fin_3D_points nil)

xfoil_wing_tail_fin		;which of the three is analysed: 0 -> wing, 1 -> tail, 2 -> fin

)

:computed-slots
(

(x_foil_points (if (eql (the xfoil_wing_tail_fin) 0)
					(the xfoil_wing_3D_points)
					
					(if (eql (the xfoil_wing_tail_fin) 1)
						(the xfoil_tail_3D_points)
						
						(when (eql (the xfoil_wing_tail_fin) 2)
							(the xfoil_fin_3D_points)
						)
					)	
				)
)

;Retrieving CL-max and Alpha stall:

(cl-plot	(the xfoil-polar cl)) 		;;; retrieving the cl from the polar - an array
(alfa-plot	(the xfoil-polar alfa))		;;; retrieving the AoA

	(CL-max-value-init (mapcar #'(lambda (x)
											(make-point x 0 0)
								 )
									(the cl-plot)
					    )
	)
						  
	(CL-max-value (get-x (most 'get-x (the CL-max-value-init) ))) 		;;;value of clmax
		  
	(position-clmax (position (the CL-max-value) (the cl-plot)))		;;;  (position #\a "baobab" :from-end t) =>  4
		  
	(alpha-CL-max-value (nth (the position-clmax) (the alfa-plot))) 	;;;value of alpha for clmax


;end of computed-slots:
)


:objects
(;; the curve is constructed here through the points of the section. For the xfoil capability module, any curve object that represents an airfoil can be used as input (-> :curve-in )
 (airfoil-curve-object 	:type 'fitted-curve
		       
						:points 
										(the x_foil_points)
 )

 
;; xfoil class to obtain a set of polars for one airfoil for a given range of alpha's (Cl-alpha, Cd-alpha, Cm-alpha, Xtr-alpha)
 (xfoil-polar :type 'section-polar    ;; the points of the section are written without resampling, see xfoil-section-polar.lisp
	      :section-points (the x_foil_points)
	      :curve-in (the airfoil-curve-object) ;; specify the 2D airfoil curve object that you want to analyze: should be defined in x-y plane, 
	                                           ;; chord parallel to x-axis, LE pointing to the negative x-direction
	      
	      :data-folder *xfoil-folder*  ;;specify the location of the xfoil.exe program file
	      :mach-number 0
	      :reynolds-number 10E6
	      :no-panels 350                 ;; thin sections need many panels around the leading edge (XFOIL allows up to 364)
	      :lower-alfa 0                  ;; starting alpha of requested polar, [deg] - with attached flow
	      :upper-alfa 30                 ;; final alpha of requested polar, [deg]
	      :alfa-increment 0.5)           ;; alpha increment of requested polar, [deg]


;; xfoil class to analyse a single operating point of an airfoil at a given alpha (Cl, Cd, Cm, boundary layer properties)
 (xfoil-point :type 'xfoil-analysis-pointBL
	      :curve-in (the airfoil-curve-object)  ;;see above
	      :data-folder *xfoil-folder*           ;;specify the location of the xfoil.exe program file
	      :mach-number 0
	      :reynolds-number 10E6
	      :alfa-in 3)   ;; angle-of-attack for which to analyse airfoil, [deg]
))


