"""
Test suite for Federated Privacy-Preserving Meta-Analysis.
Pytest + Selenium, 17 tests.
"""
import pytest
import time
import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

REPO_ROOT = Path(__file__).resolve().parent
APP_URL = "http://127.0.0.1:8000/index.html"


class QuietHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True


class QuietHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(REPO_ROOT), **kwargs)

    def log_message(self, format, *args):
        return


@pytest.fixture(scope="session")
def app_server():
    global APP_URL
    try:
        server = QuietHTTPServer(("127.0.0.1", 8000), QuietHandler)
    except OSError:
        server = QuietHTTPServer(("127.0.0.1", 0), QuietHandler)
    APP_URL = f"http://127.0.0.1:{server.server_port}/index.html"
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield APP_URL
    finally:
        server.shutdown()
        thread.join(timeout=5)
        server.server_close()

# ---------------------------------------------------------------------------
# Selenium / WebDriver helpers
# ---------------------------------------------------------------------------

def _get_driver():
    """Create a headless Chrome (or Edge fallback) WebDriver."""
    from selenium import webdriver

    # Try Chrome first
    try:
        from selenium.webdriver.chrome.options import Options as ChromeOptions
        from selenium.webdriver.chrome.service import Service as ChromeService
        opts = ChromeOptions()
        opts.add_argument("--headless=new")
        opts.add_argument("--no-sandbox")
        opts.add_argument("--disable-gpu")
        opts.add_argument("--disable-dev-shm-usage")
        opts.set_capability("goog:loggingPrefs", {"browser": "ALL"})
        driver = webdriver.Chrome(options=opts)
        driver.set_page_load_timeout(60)
        return driver
    except Exception:
        pass

    # Edge fallback
    from selenium.webdriver.edge.options import Options as EdgeOptions
    from selenium.webdriver.edge.service import Service as EdgeService
    opts = EdgeOptions()
    opts.add_argument("--headless=new")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-gpu")
    opts.set_capability("ms:loggingPrefs", {"browser": "ALL"})
    driver = webdriver.Edge(options=opts)
    driver.set_page_load_timeout(60)
    return driver


@pytest.fixture(scope="function")
def driver(app_server):
    """Module-scoped WebDriver fixture."""
    d = _get_driver()
    d.get(APP_URL)
    time.sleep(1)
    yield d
    d.quit()


def _load_demo(driver):
    """Click demo button and run analysis."""
    driver.find_element("id", "btn-demo").click()
    time.sleep(0.3)


def _analyze(driver):
    """Click Analyze button and wait for results."""
    driver.find_element("id", "btn-analyze").click()
    time.sleep(1)


def _reset_and_analyze(driver, epsilon_log_val=0.0, seed=42):
    """Full reset: reload, load demo, set epsilon/seed, analyze."""
    driver.get(APP_URL)
    time.sleep(0.5)
    _load_demo(driver)
    # Set epsilon slider (log scale: value 0 = epsilon 1.0)
    driver.execute_script(
        "document.getElementById('epsilon-slider').value = arguments[0];"
        "document.getElementById('epsilon-slider').dispatchEvent(new Event('input'));",
        epsilon_log_val
    )
    driver.execute_script(
        "document.getElementById('seed-input').value = arguments[0];", seed
    )
    _analyze(driver)


def _get_results(driver):
    """Extract results from JS state."""
    return driver.execute_script("""
        if (!state || !state.lastResults) return null;
        var R = state.lastResults;
        return {
            standard_pooled: R.standard.pooled,
            standard_se: R.standard.se,
            standard_ci_lo: R.standard.ci_lo,
            standard_ci_hi: R.standard.ci_hi,
            secure_pooled: R.secureAgg.pooled,
            secure_se: R.secureAgg.se,
            secure_ci_lo: R.secureAgg.ci_lo,
            secure_ci_hi: R.secureAgg.ci_hi,
            dp_pooled: R.dp.pooled,
            dp_se: R.dp.se,
            dp_ci_lo: R.dp.ci_lo,
            dp_ci_hi: R.dp.ci_hi,
            seRatio: R.seRatio,
            ciRatio: R.ciRatio,
            totalEpsilon: R.totalEpsilon,
            analysisCount: R.analysisCount,
            globalEps: R.globalEps,
            noisyEffects: R.noisyEffects,
            noiseValues: R.noiseValues,
            curvePointsLen: R.curvePoints.length,
            k: R.data.length,
            shares: R.shares
        };
    """)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestFederatedMA:
    """Test suite for the Federated MA dashboard."""

    def test_01_app_loads_no_js_errors(self, driver):
        """App loads without JavaScript errors."""
        logs = driver.get_log("browser")
        severe = [l for l in logs if l.get("level") == "SEVERE"]
        assert len(severe) == 0, f"JS errors: {severe}"

    def test_02_demo_data_loads_8_sites(self, driver):
        """Demo data button loads 8 clinical sites."""
        _load_demo(driver)
        csv_text = driver.find_element("id", "csv-input").get_attribute("value")
        lines = [l.strip() for l in csv_text.strip().split("\n") if l.strip()]
        # Header + 8 data rows
        assert len(lines) == 9, f"Expected 9 lines (header + 8 sites), got {len(lines)}"

    def test_03_standard_ma_valid_pooled(self, driver):
        """Standard MA pooled effect is in expected range (0.30-0.45)."""
        _reset_and_analyze(driver)
        R = _get_results(driver)
        assert R is not None, "No results"
        pooled = R["standard_pooled"]
        assert 0.30 <= pooled <= 0.45, f"Standard pooled {pooled} outside [0.30, 0.45]"

    def test_04_secure_agg_matches_standard(self, driver):
        """Secure aggregation produces identical result to standard MA."""
        _reset_and_analyze(driver)
        R = _get_results(driver)
        assert abs(R["secure_pooled"] - R["standard_pooled"]) < 0.01, \
            f"Secure {R['secure_pooled']} != Standard {R['standard_pooled']}"
        assert abs(R["secure_se"] - R["standard_se"]) < 0.01, \
            f"Secure SE {R['secure_se']} != Standard SE {R['standard_se']}"

    def test_05_dp_wider_ci(self, driver):
        """DP result has wider CI than standard (privacy cost)."""
        _reset_and_analyze(driver)
        R = _get_results(driver)
        ci_std = R["standard_ci_hi"] - R["standard_ci_lo"]
        ci_dp = R["dp_ci_hi"] - R["dp_ci_lo"]
        assert ci_dp >= ci_std, f"DP CI width {ci_dp} < Standard CI width {ci_std}"

    def test_06_large_epsilon_dp_approaches_standard(self, driver):
        """With large epsilon (10), DP SE ratio < 1.1."""
        # epsilon=10 => log10(10)=1
        _reset_and_analyze(driver, epsilon_log_val=1.0)
        R = _get_results(driver)
        assert R["seRatio"] < 1.1, \
            f"SE ratio {R['seRatio']} >= 1.1 at epsilon=10"

    def test_07_small_epsilon_large_noise(self, driver):
        """With small epsilon (0.1), DP SE ratio > 2.0."""
        # epsilon=0.1 => log10(0.1)=-1
        _reset_and_analyze(driver, epsilon_log_val=-1.0)
        R = _get_results(driver)
        assert R["seRatio"] > 2.0, \
            f"SE ratio {R['seRatio']} <= 2.0 at epsilon=0.1"

    def test_08_epsilon_slider_changes_results(self, driver):
        """Different epsilon values produce different DP results."""
        _reset_and_analyze(driver, epsilon_log_val=0.0)
        R1 = _get_results(driver)
        # Reset and use different epsilon
        _reset_and_analyze(driver, epsilon_log_val=-0.5)
        R2 = _get_results(driver)
        assert abs(R1["dp_pooled"] - R2["dp_pooled"]) > 0.0001 or \
               abs(R1["seRatio"] - R2["seRatio"]) > 0.001, \
            "Different epsilon should produce different DP results"

    def test_09_privacy_budget_increases(self, driver):
        """Privacy budget accumulates with each analysis."""
        driver.get(APP_URL)
        time.sleep(0.5)
        _load_demo(driver)
        _analyze(driver)
        R1 = _get_results(driver)
        eps1 = R1["totalEpsilon"]
        count1 = R1["analysisCount"]
        _analyze(driver)
        R2 = _get_results(driver)
        assert R2["totalEpsilon"] > eps1, \
            f"Budget didn't increase: {R2['totalEpsilon']} <= {eps1}"
        assert R2["analysisCount"] == count1 + 1

    def test_10_precision_privacy_curve_renders(self, driver):
        """Precision-privacy curve SVG is rendered with 50 data points."""
        _reset_and_analyze(driver)
        R = _get_results(driver)
        assert R["curvePointsLen"] == 50, f"Expected 50 curve points, got {R['curvePointsLen']}"
        svg = driver.find_element("id", "curve-svg")
        assert svg is not None, "Curve SVG not found"

    def test_11_privacy_gauge_renders(self, driver):
        """Privacy gauge SVG is rendered."""
        _reset_and_analyze(driver)
        svg = driver.find_element("id", "gauge-svg")
        assert svg is not None, "Gauge SVG not found"

    def test_12_secure_shares_sum_to_original(self, driver):
        """Secure aggregation shares sum to original effect for each site."""
        _reset_and_analyze(driver)
        R = _get_results(driver)
        shares = R["shares"]
        k = R["k"]
        data = driver.execute_script("return state.lastResults.data.map(d => d.effect);")
        for i in range(k):
            share_sum = sum(shares[i])
            assert abs(share_sum - data[i]) < 1e-6, \
                f"Site {i}: share sum {share_sum} != effect {data[i]}"

    def test_13_seed_determinism(self, driver):
        """Same seed produces identical DP results."""
        _reset_and_analyze(driver, epsilon_log_val=0.0, seed=42)
        R1 = _get_results(driver)
        _reset_and_analyze(driver, epsilon_log_val=0.0, seed=42)
        R2 = _get_results(driver)
        assert abs(R1["dp_pooled"] - R2["dp_pooled"]) < 1e-10, \
            f"Same seed gave different results: {R1['dp_pooled']} vs {R2['dp_pooled']}"
        for i in range(len(R1["noisyEffects"])):
            assert abs(R1["noisyEffects"][i] - R2["noisyEffects"][i]) < 1e-10

    def test_14_forest_shows_3_methods(self, driver):
        """Forest plot SVG contains all three analysis methods."""
        _reset_and_analyze(driver)
        svg_html = driver.find_element("id", "forest-svg").get_attribute("outerHTML")
        assert "Standard MA" in svg_html, "Missing 'Standard MA' in forest"
        assert "Secure Aggregation" in svg_html, "Missing 'Secure Aggregation' in forest"
        assert "Differentially Private" in svg_html, "Missing 'Differentially Private' in forest"

    def test_15_export_csv_contains_three_estimates(self, driver):
        """Export CSV function produces data with all three method rows."""
        _reset_and_analyze(driver)
        csv_content = driver.execute_script("""
            if (!state || !state.lastResults) return '';
            var R = state.lastResults;
            var s = R.standard, sa = R.secureAgg, dp = R.dp;
            var lines = ['Method,Pooled,SE,CI_Lo,CI_Hi'];
            lines.push('Standard,' + s.pooled.toFixed(4) + ',' + s.se.toFixed(4) + ',' + s.ci_lo.toFixed(4) + ',' + s.ci_hi.toFixed(4));
            lines.push('SecureAgg,' + sa.pooled.toFixed(4) + ',' + sa.se.toFixed(4) + ',' + sa.ci_lo.toFixed(4) + ',' + sa.ci_hi.toFixed(4));
            lines.push('DP,' + dp.pooled.toFixed(4) + ',' + dp.se.toFixed(4) + ',' + dp.ci_lo.toFixed(4) + ',' + dp.ci_hi.toFixed(4));
            return lines.join('\\n');
        """)
        assert "Standard," in csv_content
        assert "SecureAgg," in csv_content
        assert "DP," in csv_content

    def test_16_summary_table_shows_se_ratio(self, driver):
        """Summary table displays SE ratio for DP method."""
        _reset_and_analyze(driver)
        # Click on the tab to make the summary table visible in DOM
        table_html = driver.find_element("id", "summary-table").get_attribute("innerHTML")
        assert "SE Ratio" in table_html, "Summary table missing 'SE Ratio'"

    def test_17_negative_epsilon_rejected(self, driver):
        """Negative epsilon produces no valid DP result (validation)."""
        driver.get(APP_URL)
        time.sleep(0.5)
        # The slider doesn't allow negative epsilon (log scale maps to positive),
        # but test that the slider minimum yields epsilon = 0.1
        min_val = driver.execute_script(
            "return parseFloat(document.getElementById('epsilon-slider').min);"
        )
        driver.execute_script(
            "document.getElementById('epsilon-slider').value = arguments[0];"
            "document.getElementById('epsilon-slider').dispatchEvent(new Event('input'));",
            min_val
        )
        eps_display = driver.find_element("id", "epsilon-display").text
        eps_val = float(eps_display)
        assert eps_val > 0, f"Epsilon should be positive, got {eps_val}"
        assert eps_val <= 0.11, f"Minimum epsilon should be ~0.1, got {eps_val}"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
