.PHONY: termux
termux:
	@set -eu; \
	stage=$$(mktemp -d); \
	trap 'rm -rf "$$stage"' EXIT; \
	python -m pip download --only-binary=:all: --require-hashes --no-deps \
	    -r packaging/termux/requirements.txt --dest "$$stage/wheels"; \
	cp packaging/termux/pkgforge.yaml "$$stage/pkgforge.yaml"; \
	printf '\n  lib/pkgforge/wheels:\n    source: "%s/wheels"\n    source_recurse: true\n' \
	    "$$stage" >> "$$stage/pkgforge.yaml"; \
	termux-create-package "$$stage/pkgforge.yaml" --deb-dir dist
