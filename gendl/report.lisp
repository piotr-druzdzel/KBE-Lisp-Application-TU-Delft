;; Everything the application says about one aircraft, as files.

(load "gendl/start.lisp")
(load "gendl/json.lisp")
(load "gendl/sizing.lisp")
(in-package :gdl-user)

(defparameter *aircraft* (make-object 'KBE-ASSIGNMENT :input-name (uiop:getenv "INPUT")))

(defun json-section (cut xfoil)
  "A section as XFOIL received it, and its polar: angle of attack, c_l, c_d, c_dp, c_m and both transition points."
  (json-object (list (list 'thickness (json (the-object cut section-relative-thickness)))
                     (list 'cl_max (json (the-object xfoil CL-max-value)))
                     (list 'stall_angle (json (the-object xfoil alpha-CL-max-value)))
                     (list 'section (json (the-object xfoil xfoil-polar coord-points coordinate-points)))
                     (list 'polar (json (the-object xfoil xfoil-polar output-data))))))

(defun copy-output (name path)
  (uiop:copy-file path (format nil "~a/~a" (uiop:getenv "OUTPUT") name)))

(let ((fin? (/= 3 (the-object *aircraft* airplane tail-type))))   ; a V-tail has no fin

  (write-output "sizing.json" (json-sizing *aircraft*))
  (write-output "surfaces.json" (json-surfaces *aircraft*))

  (write-output "sections.json"
    (json-object
     (list* (list 'wing (json-section (the-object *aircraft* cutting-wing-x-foil) (the-object *aircraft* X-foil-wing)))
            (list 'tail (json-section (the-object *aircraft* cutting-tail-x-foil) (the-object *aircraft* X-foil-tail)))
            (when fin?
              (list (list 'fin (json-section (the-object *aircraft* cutting-fin-x-foil) (the-object *aircraft* X-foil-fin))))))))

  (copy-output "three-view.pdf" (the-object *aircraft* PDF_views Generate-PDF-Views))
  (copy-output "xfoil-wing.pdf" (the-object *aircraft* PDF_wing_plots Generate-PDF-Xfoil-wing))
  (copy-output "xfoil-tail.pdf" (the-object *aircraft* PDF_tail_plots Generate-PDF-Xfoil-tail))
  (when fin? (copy-output "xfoil-fin.pdf" (the-object *aircraft* PDF_fin_plots Generate-PDF-Xfoil-fin)))

  (the-object *aircraft* airplane Generate-Q3D-input)
  (copy-output "q3d-input.m" (the-object *aircraft* airplane Q3D-file-path)))
