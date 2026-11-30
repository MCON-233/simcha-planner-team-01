from abc import ABC, abstractmethod


class SimchaStrategy(ABC):
    """Everything that changes from one kind of simcha to another."""

    key: str     # what we save in the database, e.g. "bar_mitzvah"
    label: str   # what the host sees, e.g. "Bar mitzvah"

    @abstractmethod
    def planning_instructions(self) -> str:
        """What the AI should know about planning this kind of simcha."""

    @abstractmethod
    def starter_checklist(self) -> list[str]:
        """The first checklist items for a new event of this kind."""


class BarMitzvah(SimchaStrategy):
    key = "bar_mitzvah"
    label = "Bar mitzvah"

    def planning_instructions(self):
        return ("The simcha is a bar mitzvah: a boy turns 13, is called to the Torah, "
                "and the family hosts a kiddush or a seudah.")

    def starter_checklist(self):
        return ["Confirm the date with the shul", "Arrange leining lessons",
                "Book the hall or kiddush room", "Choose a caterer", "Send invitations"]


class BatMitzvah(SimchaStrategy):
    key = "bat_mitzvah"
    label = "Bat mitzvah"

    def planning_instructions(self):
        return ("The simcha is a bat mitzvah: a girl turns 12, often marked with a "
                "chesed project, a dvar Torah, and a party or seudah.")

    def starter_checklist(self):
        return ["Choose a chesed project", "Prepare a dvar Torah",
                "Book the venue", "Choose a caterer", "Send invitations"]


class Vort(SimchaStrategy):
    key = "vort"
    label = "Vort"

    def planning_instructions(self):
        return ("The simcha is a vort: an engagement party, usually planned on short notice, "
                "often in a home, for both families and their friends.")

    def starter_checklist(self):
        return ["Agree on the date with the other family", "Choose the home or hall",
                "Order food platters", "Tell family and friends"]


class ShevaBrachos(SimchaStrategy):
    key = "sheva_brachos"
    label = "Sheva brachos"

    def planning_instructions(self):
        return ("The simcha is a sheva brachos: a festive meal in the week after a wedding, "
                "hosted by friends or family, with seven blessings and a minyan.")

    def starter_checklist(self):
        return ["Confirm the evening with the couple", "Make sure there is a minyan",
                "Plan the menu", "Arrange who says each bracha"]


# The registry: the one list of simchas the app knows.
# A new kind of simcha is one new class above and one new entry here.
SIMCHA_TYPES: dict[str, SimchaStrategy] = {
    simcha.key: simcha for simcha in (BarMitzvah(), BatMitzvah(), Vort(), ShevaBrachos())
}
