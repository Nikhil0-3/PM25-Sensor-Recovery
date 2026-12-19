.PHONY: all verify
all:
	$(MAKE) -C code all
verify:
	$(MAKE) -C code verify
.PHONY: publication
publication:
	$(MAKE) -C code publication
