class SafetyResult:

    __safe = False
    __note = None

    def __init__(self, safe, note=None):
        self.__safe = safe
        self.__note = note


    def is_safe(self):
        return self.__is_safe


    def get_note(self):
        return self.__note