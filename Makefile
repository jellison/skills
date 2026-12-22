.DEFAULT_GOAL := help
.PHONY: help version build check release-patch release-minor release-major release

PYTHON ?= python3
DRY_RUN ?=
RELEASE_FLAGS := $(if $(filter-out 0 false no off,$(DRY_RUN)),--dry-run,)

help:
	@echo "Targets:"
	@echo "  make version                            Print the current version from src/plugin.json"
	@echo "  make build                              Generate plugins/ and marketplace manifests from src/"
	@echo "  make check                              Run sync, Claude Code, Codex, Antigravity, voice, and release checks"
	@echo "  make release-patch [DRY_RUN=1]          Bump patch version (X.Y.Z -> X.Y.Z+1), build, check, commit, and tag"
	@echo "  make release-minor [DRY_RUN=1]          Bump minor version (X.Y.Z -> X.Y+1.0), build, check, commit, and tag"
	@echo "  make release-major [DRY_RUN=1]          Bump major version (X.Y.Z -> X+1.0.0), build, check, commit, and tag"
	@echo "  make release VERSION=x.y.z [DRY_RUN=1]  Release an explicit semver version (optional leading v)"

version:
	@$(PYTHON) scripts/release.py --current

build:
	$(PYTHON) scripts/build.py

check:
	$(PYTHON) scripts/build.py --check
	scripts/ci-check.sh
	$(PYTHON) scripts/check-codex.py
	$(PYTHON) scripts/check-agy.py
	$(PYTHON) scripts/check-build.py
	$(PYTHON) scripts/check-voice.py
	$(PYTHON) scripts/check-release.py

release-patch:
	$(PYTHON) scripts/release.py $(RELEASE_FLAGS) patch

release-minor:
	$(PYTHON) scripts/release.py $(RELEASE_FLAGS) minor

release-major:
	$(PYTHON) scripts/release.py $(RELEASE_FLAGS) major

release:
	@if [ -z "$(VERSION)" ]; then \
		echo "Usage: make release VERSION=x.y.z [DRY_RUN=1]" >&2; \
		exit 2; \
	fi
	$(PYTHON) scripts/release.py $(RELEASE_FLAGS) --version "$(VERSION)"
