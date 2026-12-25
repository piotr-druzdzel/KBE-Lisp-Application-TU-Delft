;; The application's XFOIL analysis of airfoils that have been measured in a wind tunnel, as JSON.

(load "gendl/start.lisp")
(load "gendl/json.lisp")
(in-package :gdl-user)

(defun naca-points (name)
  "The outline of a NACA airfoil with four digits, from the trailing edge over the upper side to the nose and back."
  (let* ((digits (map 'list #'digit-char-p name))
         (camber (/ (first digits) 100.0d0))
         (place (/ (second digits) 10.0d0))     ; of the highest camber
         (thickness (/ (+ (* 10 (third digits)) (fourth digits)) 100.0d0))
         (stations (loop for i from 0 to 80 collect (/ (- 1 (cos (* pi (/ i 80)))) 2))))
    (flet ((point (x side)
             (let* ((half (* 5 thickness (+ (* 0.2969d0 (sqrt x)) (* -0.1260d0 x) (* -0.3516d0 (expt x 2))
                                            (* 0.2843d0 (expt x 3)) (* -0.1015d0 (expt x 4)))))
                    (length (if (< x place) place (- 1 place)))
                    (height (* camber (- 1 (expt (/ (- place x) length) 2))))
                    (slope (atan (* 2 camber (/ (- place x) (expt length 2))))))
               (make-point (- x (* side half (sin slope))) (+ height (* side half (cos slope))) 0))))
      (append (mapcar #'(lambda (x) (point x 1)) (reverse stations))
              (mapcar #'(lambda (x) (point x -1)) (rest stations))))))

(defun json-maximum-lift (name)
  (let ((xfoil (make-object 'example-xfoil :xfoil_wing_tail_fin 0 :xfoil_wing_3D_points (naca-points name))))
    (json-object (list (list 'cl_max (json (the-object xfoil CL-max-value)))
                       (list 'stall_angle (json (the-object xfoil alpha-CL-max-value)))))))

(write-output "xfoil-check.json"
  (json-object (mapcar #'(lambda (name) (list (format nil "NACA ~a" name) (json-maximum-lift name)))
                       '("0006" "0009" "1408" "1410" "1412" "2412" "2415" "2418"))))
