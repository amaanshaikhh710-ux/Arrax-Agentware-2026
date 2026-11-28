"""Example integration snippets for ARRAX MySQL database support.

Run this file to verify the adapter can connect and save records.
"""

import database


def main():
    print("Initializing ARRAX database...")
    if not database.initialize_database():
        print("Database initialization failed. Check .env credentials and MySQL server.")
        return

    print("Database initialized successfully.")

    print("Saving a demo chat session...")
    chat_id = database.save_chat_session("hello arrrax", "Hello sir, I am ready.")
    print("chat_sessions id:", chat_id)

    print("Saving a demo memory entry...")
    memory_id = database.save_memory("remember this command", "Saved in memory.")
    print("memory id:", memory_id)

    print("Saving a demo automation log...")
    automation_id = database.save_automation_log(
        "open chrome",
        "Opening Chrome sir.",
        permission="user",
        safe_mode=True,
        details="automation route triggered"
    )
    print("automation_logs id:", automation_id)

    print("Saving a demo project...")
    project_id = database.save_project("demo project", "C:/ARRAX_Projects/demo", "Demo project created by example")
    print("projects id:", project_id)

    print("Saving a screenshot record...")
    screenshot_id = database.save_screenshot("C:/ARRAX_Projects/demo/screenshot.png", "Demo screenshot")
    print("screenshot_history id:", screenshot_id)

    print("Saving an active window record...")
    active_id = database.save_active_window("Demo Window", "Example active window entry")
    print("active_windows id:", active_id)

    print("All test inserts completed.")


if __name__ == "__main__":
    main()
