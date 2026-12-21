
import time
from selenium.webdriver.common.by import By
from conftest import BASE


def test_home_page_loads(driver):
    driver.get(BASE)
    assert "ShopMicro" in driver.title


def test_seed_products_listed(driver):
    driver.get(BASE)
    rows = driver.find_elements(By.CSS_SELECTOR, "#product-table tr")

    # At least one product should be displayed.
    assert len(rows) >= 1
    assert driver.find_element(By.ID, "product-table").text.strip() != ""


def test_add_product(driver):
    driver.get(BASE)
    driver.find_element(By.ID, "p-name").send_keys("Keyboard")
    driver.find_element(By.ID, "p-price").send_keys("45")
    driver.find_element(By.ID, "add-btn").click()

    time.sleep(1)

    assert "Product added" in driver.find_element(By.ID, "message").text
    assert "Keyboard" in driver.find_element(By.ID, "product-table").text


def test_place_order(driver):
    driver.get(BASE)
    driver.find_element(By.ID, "o-product-id").send_keys("1")
    driver.find_element(By.ID, "o-qty").send_keys("2")
    driver.find_element(By.ID, "order-btn").click()

    time.sleep(1)

    assert "Order placed" in driver.find_element(By.ID, "message").text

    # Product ID 1 costs 45.00; quantity 2 gives a total of 90.00.
    assert "90.0" in driver.find_element(By.ID, "orders-table").text


def test_order_unknown_product_shows_error(driver):
    driver.get(BASE)
    driver.find_element(By.ID, "o-product-id").send_keys("9999")
    driver.find_element(By.ID, "o-qty").send_keys("1")
    driver.find_element(By.ID, "order-btn").click()

    time.sleep(1)

    assert "Error" in driver.find_element(By.ID, "message").text
