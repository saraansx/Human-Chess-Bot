from selenium.webdriver.remote.webdriver import WebDriver
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

def char_to_num(char):
    return ord(char) - ord("a") + 1

def attach_to_session(executor_url, session_id):
    original_execute = WebDriver.execute

    def new_command_execute(self, command, params=None):
        if command == "newSession":

            return {'value': {'sessionId': session_id, 'capabilities': {}}}
        else:
            return original_execute(self, command, params)

    WebDriver.execute = new_command_execute

    options = Options()
    driver = webdriver.Remote(command_executor=executor_url, options=options)
    driver.session_id = session_id

    WebDriver.execute = original_execute

    return driver
