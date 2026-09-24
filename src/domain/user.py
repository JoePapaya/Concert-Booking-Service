from domain.exceptions import EmptyNameError, InvalidEmailError


class User:
    def __init__(self, name : str, email : str):
        if name == "":
            raise EmptyNameError(name)
        if "@" not in email:
            raise InvalidEmailError(email)

        self.name = name
        self.email = email

