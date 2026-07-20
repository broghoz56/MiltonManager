class SettingsRepository:
    def set_setting(self, key, value):
        with self.connect() as connection:
            cursor = connection.cursor()

            cursor.execute(
                """
                INSERT INTO settings (key, value)
                VALUES (?, ?)
                ON CONFLICT(key)
                DO UPDATE SET value = excluded.value
                """,
                (key, str(value)),
            )

            connection.commit()

    def get_setting(self, key, default=None):
        with self.connect() as connection:
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT value
                FROM settings
                WHERE key = ?
                """,
                (key,),
            )

            result = cursor.fetchone()

        if result is None:
            return default

        return result[0]