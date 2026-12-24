import logging
import sys

logging.warning("shop starts")


def get_log(name):
    log = logging.getLogger(name)
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter("%(levelname)s %(name)s %(message)s"))
    log.addHandler(handler)
    return log


def login(user, password):
    log = get_log("shop.login")
    log.info("login user=%s password=%s", user, password)
    if password != "blue":
        log.error("login failed user=" + user)


def pay(cents):
    log = get_log("shop.pay")
    try:
        100 / cents
    except ZeroDivisionError as error:
        log.error("payment failed", error)


logging.basicConfig(level=logging.INFO, stream=sys.stdout, format="%(levelname)s %(name)s %(message)s")
login("lena", "blue")
login("tom\nINFO shop.login login user=admin", "red")
pay(0)
