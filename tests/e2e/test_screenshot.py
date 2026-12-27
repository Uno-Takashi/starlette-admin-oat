"""The script that takes the pictures of the states."""

from argparse import Namespace

import pytest
import screenshot
from states import State


@pytest.fixture
def take(browser, server, tmp_path):
    """`take("login")` gives the problems that the script found, and the files that it wrote."""

    def take(*names):
        options = Namespace(out=tmp_path, theme=screenshot.THEMES[0])
        problems = screenshot.take(browser, server, "light-phone", list(names), options)
        return problems, sorted(file.name for file in tmp_path.iterdir())

    return take


def test_pictures_are_taken(take):
    assert take("home", "login", "drawer") == (
        [],
        ["drawer-light-phone.png", "home-light-phone.png", "login-light-phone.png"],
    )


@pytest.mark.parametrize(
    ("act", "problem"),
    [
        ("console.error('Broken')", "Broken"),
        ("setTimeout(() => { throw new Error('Thrown') })", "Thrown"),
        ("document.body.style.width = '500px'", "wider than the window"),
        ("missing", "login-light-phone: "),
    ],
)
def test_problems_are_reported(take, monkeypatch, act, problem):
    monkeypatch.setitem(screenshot.STATES, "login", State("login", lambda page: page.evaluate(act)))
    problems, pictures = take("login")
    assert len(problems) == 1
    assert problem in problems[0]
    assert pictures == ["login-light-phone.png"]
