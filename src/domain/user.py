from domain.exceptions import EmptyNameError, InvalidEmailError
from domain.enums import UserRole

class User:
    def __init__(self, id : int, name : str, email : str, password : str, role : UserRole):
        if name == "":
            raise EmptyNameError(name)
        if "@" not in email:
            raise InvalidEmailError(email)
        self.id = id
        self.name = name
        self.email = email
        self.password = password
        self.role = role


