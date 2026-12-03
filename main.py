from auth import LoginPage

if __name__ == "__main__":
    app = LoginPage()
    try:
        app.mainloop()
    finally:
        app.close_db()
