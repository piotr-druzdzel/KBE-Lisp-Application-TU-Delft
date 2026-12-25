;; Starts Gendl and loads the application from source/ with `cl-lite`, as in commercial GDL.

(in-package :gdl-user)

(gdl::initialize)
(load-quicklisp)
(gdl:start-gdl!)

;; The sources start XFOIL through a function of Allegro Common Lisp, the Lisp below commercial GDL.
;; Here it runs the XFOIL of the image. The lines in front of its input turn the graphics window off.
(defpackage :excl.osi (:use :common-lisp) (:export #:command-output))

(defun excl.osi:command-output (command &key directory input)
  (declare (ignore command))
  (uiop:run-program '("timeout" "60" "xfoil")
                    :directory directory
                    :input (make-string-input-stream (format nil "plop~%g~%~%~a" input))
                    :output :string
                    :error-output :string
                    :ignore-error-status t))

;; diagram.lisp, a file of the course, has an input named line-thickness, a name that Gendl reserves.
(setq gdl::*error-on-reserved-words?* nil)

(cl-lite "/app/")
