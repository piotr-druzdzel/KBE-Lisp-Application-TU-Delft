;; One aircraft with each of the six tail types, and each of them with the fin in place and moved forward
;; by 10 % of the aft cone: the sizes, and the surfaces as they are drawn for these sizes.

(load "gendl/start.lisp")
(load "gendl/json.lisp")
(load "gendl/sizing.lisp")
(in-package :gdl-user)

(defparameter *aircraft* (make-object 'KBE-ASSIGNMENT :input-name (uiop:getenv "INPUT")))

(dolist (stagger '(0 10))
  (dolist (tail-type '(0 1 2 3 4 5))
    (the-object *aircraft* airplane (set-slot! :type-of-tail tail-type))
    (the-object *aircraft* airplane (set-slot! :staggering_VT stagger))
    (write-output (format nil "tail-type-~d-stagger-~d.json" tail-type stagger)
                  (json-object (list (list 'sizing (json-sizing *aircraft*))
                                     (list 'surfaces (json-surfaces *aircraft*)))))))
