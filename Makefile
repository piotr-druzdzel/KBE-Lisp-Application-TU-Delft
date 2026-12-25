# The application runs in a container (Docker); figures and checks are Python (uv).
#   make image            Gendl with the application, and XFOIL
#   make browser          the application at http://localhost:9080
#   make -j4 runs         run it for the six aircraft, with every tail type, and check XFOIL (into build/)
#   make -j4 results      the same, and rebuild results/ from it
#   make figures          the pictures of the README from results/
#   make check            the tests

AIRCRAFT := Boeing_747 Douglas_DC_10_30 Antonov_148 Embraer_145 Cessna_Citation Cirrus_SF50
folder    = $(shell echo $(1) | tr A-Z a-z)
REPORTS  := $(foreach a,$(AIRCRAFT),build/$(call folder,$(a)))
TAILS    := $(addsuffix -tails,$(REPORTS))
XFOIL    := build/xfoil-check
input     = input_$(firstword $(foreach a,$(AIRCRAFT),$(if $(filter $(1),$(call folder,$(a))),$(a)))).dat

.PHONY: image browser runs results figures check $(REPORTS) $(TAILS) $(XFOIL)

image:
	docker build --tag kbe --file gendl/Dockerfile .

browser: image
	docker run --rm --publish 127.0.0.1:9080:9080 kbe browser

$(REPORTS): image
	@mkdir -p $@
	docker run --rm --network none kbe report $(call input,$(notdir $@)) 2> $@.log | tar -x -C $@

$(TAILS): image
	@mkdir -p $@
	docker run --rm --network none kbe tail-types $(call input,$(patsubst %-tails,%,$(notdir $@))) 2> $@.log | tar -x -C $@

$(XFOIL): image
	@mkdir -p $@
	docker run --rm --network none kbe xfoil-check 2> $@.log | tar -x -C $@

runs: $(REPORTS) $(TAILS) $(XFOIL)

results: runs
	cd tools && uv run python collect.py

figures:
	cd tools && uv run python figures.py

check:
	cd tools && uv run ruff check . && uv run ruff format --check . && uv run pytest
