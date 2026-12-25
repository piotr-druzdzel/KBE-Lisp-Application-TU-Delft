;; The application in Sluice, Gendl's object browser: http://localhost:9080
;; A click on AIRPLANE in the tree draws the aircraft; the inputs are on the left.

(load "gendl/start.lisp")
(in-package :gdl-user)

(define-object aircraft-browser (sluice:assembly)
  :computed-slots
  ((root-object-type 'kbe-assignment)))

(gwl:publish-gwl-app "/" 'aircraft-browser)

(format t "~&The application is ready at http://localhost:9080~%")
(finish-output)
(loop (sleep 3600))
