"""Selenium functional tests for the deployed Notes Board application."""
import os
import uuid

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


def unique_title(prefix):
    return "%s-%s" % (prefix, uuid.uuid4().hex[:8])


def add_note(driver, base_url, title, content="created by selenium"):
    driver.get(base_url + "/")
    driver.find_element(By.ID, "title").send_keys(title)
    driver.find_element(By.ID, "content").send_keys(content)
    button = driver.find_element(By.ID, "add-btn")
    button.click()
    # the form posts and redirects: wait until the page has been reloaded
    WebDriverWait(driver, 10).until(EC.staleness_of(button))


def note_titles(driver):
    return [e.text for e in driver.find_elements(By.CSS_SELECTOR, "li.note h3.note-title")]


def test_home_page_loads(driver, base_url):
    """Test 1: the home page is served and shows the expected title and heading."""
    expected_heading = os.environ.get("EXPECTED_HEADING") or "Notes Board"
    driver.get(base_url + "/")
    assert driver.title == "Notes Board"
    assert driver.find_element(By.ID, "heading").text == expected_heading


def test_add_note_is_listed(driver, base_url):
    """Test 2: a note submitted through the form is stored and shown in the list."""
    title = unique_title("added")
    add_note(driver, base_url, title)
    assert title in note_titles(driver)


def test_note_is_persisted_in_database(driver, base_url):
    """Test 3: the note is still there after a fresh page load (read back from PostgreSQL)."""
    title = unique_title("persisted")
    add_note(driver, base_url, title)
    driver.get(base_url + "/")
    assert title in note_titles(driver)


def test_delete_note(driver, base_url):
    """Test 4: a note can be deleted and disappears from the list."""
    title = unique_title("deleted")
    add_note(driver, base_url, title)
    item = [li for li in driver.find_elements(By.CSS_SELECTOR, "li.note")
            if title in li.text][0]
    delete_button = item.find_element(By.CSS_SELECTOR, "button.delete")
    delete_button.click()
    WebDriverWait(driver, 10).until(EC.staleness_of(delete_button))
    assert title not in note_titles(driver)


def test_health_endpoint_shows_database_connection(driver, base_url):
    """Test 5: the application can talk to its database container."""
    driver.get(base_url + "/health")
    body = driver.find_element(By.TAG_NAME, "body").text
    assert '"database":"connected"' in body.replace(" ", "")
