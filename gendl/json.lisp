;; Values of GDL objects as JSON.

(in-package :gdl-user)

(defun json (value)
  "A number, a point, a list, text or nil."
  (cond ((null value) "null")
        ((3d-point-p value) (json (list (get-x value) (get-y value) (get-z value))))
        ((integerp value) (format nil "~d" value))
        ((realp value) (format nil "~,7f" (coerce value 'double-float)))
        ((listp value) (format nil "[~{~a~^,~}]" (mapcar #'json value)))
        (t (format nil "\"~a\"" value))))

(defun json-object (pairs)
  "Pairs of a name and a value that is JSON already."
  (format nil "{~{~a~^,~%~}}" (mapcar #'(lambda (pair) (format nil "\"~(~a~)\": ~a" (first pair) (second pair))) pairs)))

(defun json-slots (object slots)
  (json-object (mapcar #'(lambda (slot) (list slot (json (the-object object (evaluate slot))))) slots)))

(defun part-name (object)
  "The place of an object in the tree, for example wing-assembly/wings 0/loft-inner."
  (format nil "~(~{~a~^/~}~)"
          (mapcar #'(lambda (step) (if (consp step) (format nil "~{~a~^ ~}" step) step))
                  (rest (reverse (the-object object root-path))))))

(defun json-surface (surface)
  "A drawn surface with its B-spline data."
  (multiple-value-bind (control-points weights u-knots v-knots u-degree v-degree)
      (the-object surface (b-spline-data))
    (json-object `((name ,(json (part-name surface)))
                   (control_points ,(json control-points))
                   (weights ,(json weights))
                   (u_knots ,(json u-knots)) (v_knots ,(json v-knots))
                   (u_degree ,(json u-degree)) (v_degree ,(json v-degree))))))

(defun json-surfaces (aircraft)
  (format nil "[~{~a~^,~%~}]"
          (mapcar #'json-surface
                  (remove-if-not #'(lambda (part) (and (typep part 'surface) (not (the-object part hidden?))))
                                 (the-object aircraft airplane leaves)))))

(defun write-output (name content)
  (with-open-file (out (format nil "~a/~a" (uiop:getenv "OUTPUT") name)
                       :direction :output :if-exists :supersede)
    (write-line content out)))
