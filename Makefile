UV ?= uv
OPENSPEC ?= openspec
CHANGE ?=
RUN := $(UV) run --locked
TRIVY := ghcr.io/aquasecurity/trivy@sha256:790fd66d1697395d8693d1acaa1ea702406a20f109b6fc7bac8db623eca6c06c
GITLEAKS := ghcr.io/gitleaks/gitleaks@sha256:c00b6bd0aeb3071cbcb79009cb16a60dd9e0a7c60e2be9ab65d25e6bc8abbb7f
TRIVY_CACHE := $(CURDIR)/reports/trivy-cache
SECURITY_ASSETS ?= $(CURDIR)/reports/security-assets
SECURITY_CANDIDATE ?= $(shell git rev-parse HEAD)

.PHONY: check-bench check-coverage check check-static check-specs check-test check-secrets check-dependencies check-integration check-injection check-security
check:
	$(MAKE) check-static
	$(MAKE) check-test
	$(MAKE) check-secrets
	$(MAKE) check-dependencies
	$(MAKE) check-integration
	$(MAKE) check-bench

check-specs:
	$(OPENSPEC) validate --all --strict
ifneq ($(strip $(CHANGE)),)
	$(OPENSPEC) validate "$(CHANGE)" --strict
endif

check-static: check-specs
	$(RUN) ruff format --check app mcp-server scripts tests apitest
	$(RUN) ruff check app mcp-server scripts tests apitest
	$(RUN) python scripts/check_layout.py
	$(RUN) python scripts/scenario_trace.py
	$(RUN) python apitest/run_all.py --validate-only

check-coverage:
	$(RUN) coverage run --source=app scripts/check_pytest.py -q --disable-socket tests/unit tests/api
	@for module in access chunking rate_limits; do \
		$(RUN) coverage report --precision=4 --fail-under=90 app/services/$$module.py || exit $$?; \
	done

check-bench:
	CAMPUSCLAW_BENCH_GATE=1 CAMPUSCLAW_BENCH_LEVELS=1,4,10 CAMPUSCLAW_BENCH_SAMPLES=12 CAMPUSCLAW_BENCH_QUIZZES=1000 $(RUN) python scripts/check_pytest.py -q -s tests/bench/test_teaching_bench.py

check-test: check-coverage
	$(RUN) python scripts/check_pytest.py -q tests/test_startup.py

check-secrets:
	$(RUN) python scripts/check_secrets.py "$(GITLEAKS)"

check-dependencies:
	mkdir -p "$(TRIVY_CACHE)"
	docker run --rm --mount "type=bind,src=$(TRIVY_CACHE),dst=/cache" --mount "type=bind,src=$(CURDIR)/uv.lock,dst=/scan/uv.lock,readonly" "$(TRIVY)" fs --cache-dir /cache --no-progress --include-dev-deps --scanners vuln --severity HIGH,CRITICAL --exit-code 1 /scan

check-integration:
	mkdir -p "$(TRIVY_CACHE)"
	CAMPUSCLAW_IMAGE_SCANNER="$(TRIVY)" CAMPUSCLAW_SCANNER_CACHE="$(TRIVY_CACHE)" $(RUN) python scripts/check_pytest.py -q --tb=short tests/integration tests/browser/test_teaching.py

check-injection:
	$(RUN) python apitest/run_all.py --injection

check-security:
	$(RUN) python scripts/check_security.py --candidate "$(SECURITY_CANDIDATE)" --assets "$(SECURITY_ASSETS)" --cache "$(TRIVY_CACHE)" --gitleaks "$(GITLEAKS)" --trivy "$(TRIVY)"
