from dataclasses import dataclass




#dataclass bruges til at sætte dette objekt til at være immutable så der ikke kan ændres i det senere i koden ved en fejl
@dataclass(frozen=True)

class TicketPrice:
    amount: float
    currency : str = "DKK"

    def __post_init__(self):
        # Nu tjekker vi, om de data, som Python lige har lagt ind, overholder vores regler:
        if self.amount < 0:
            raise ValueError("Prisen kan ikke være negativ")