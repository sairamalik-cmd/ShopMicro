import os, time, pytest, requests
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service

BASE = os.getenv("BASE_URL", "http://frontend:5000")

@pytest.fixture(scope="session", autouse=True)
def wait_for_app():
    for _ in range(60):
        try:
            if requests.get(BASE + "/", timeout=3).status_code == 200:
                return
        except Exception:
            pass
        time.sleep(2)
    pytest.exit("App did not become ready")

@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item, call):
    rep = (yield).get_result()
    setattr(item, "rep_" + rep.when, rep)

@pytest.fixture
def driver(request):
    o = Options()
    for a in ["--headless=new", "--no-sandbox", "--disable-dev-shm-usage", "--window-size=1280,900"]:
        o.add_argument(a)
    o.binary_location = "/usr/bin/chromium"
    d = webdriver.Chrome(service=Service("/usr/bin/chromedriver"), options=o)
    yield d
    rep = getattr(request.node, "rep_call", None)
    if rep is not None and rep.failed:
        os.makedirs("/reports/screenshots", exist_ok=True)
        d.save_screenshot(f"/reports/screenshots/{request.node.name}.png")
    d.quit()
