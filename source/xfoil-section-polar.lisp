;The XFOIL interface of the course (xfoil-analysis-polar.lisp) takes new points on the curve it is given.
;Here the points of the section are written as they are, because they contain the exact leading edge:

(define-object section-coordinate-writer (analysis-coordinate-writer)

:input-slots
	(section-points)

:computed-slots
	((coordinate-points (mapcar #'(lambda (point) (list (get-x point) (get-y point))) (the section-points))))
)


(define-object section-polar (xfoil-analysis-polar)

:input-slots
	(section-points)

:computed-slots
(
;The interface deletes the old files and writes the new ones in slots that keep their value. After a change of
;the aircraft the old files would stay, and XFOIL adds its results to a polar that exists. So both slots are
;evaluated before every run:
	(clear-folder 
		(dolist (name (list (the input-file) (the output-file1) (the output-file2)))
			(let ((path (merge-pathnames name (the data-folder))))
				(when (probe-file path) (delete-file path))))
		:uncached
	)

	(write-coord-file (the coord-points (write-points)) :uncached)
)

:functions
(
;XFOIL 6.99 writes nine columns into a polar and older versions seven, the interface reads lines of seven:
	(read-points (file-name)
		(with-open-file (in file-name)
			(loop
				for line = (read-line in nil)
				while line
				for row = (ignore-errors (read-from-string (string-append "(" line ")")))
				when (and (>= (length row) 7) (every #'numberp row))
				collect (subseq row 0 7)
			)
		)
	)
)

:objects
(
	(coord-points
			:type 'section-coordinate-writer
			
			:section-points (the section-points)
			:curve-in 		(the curve-in)
			:data-folder 	(the data-folder)
			:input-file 	(the input-file)
	)
)
)
