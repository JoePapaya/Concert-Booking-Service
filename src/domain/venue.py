from domain.exceptions import EmptyAddressError, EmptyNameError, CapacityError

class Venue:
    def __init__(self,id : int, name : str, address : str, capacity : int):
        if name == "":
            raise EmptyNameError(name)
        if address == "":
            raise EmptyAddressError(address)
        if capacity < 1:
            raise CapacityError(capacity)
        self.id = id
        self.name = name
        self.address = address
        self.capacity = capacity
        self.booked_count = 0


    def reserver_booking(self):
        if self.booked_count >= self.capacity:
            raise CapacityError(self.capacity)
        self.booked_count += 1
    