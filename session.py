class Session:
    def __init__(self):
        self.user = None

    def login(self, username):
        self.user = username

    def logout(self):
        self.user = None

    def is_logged_in(self):
        return self.user is not None