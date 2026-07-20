class FishingRepository:
    def add_fish_catch(
        self,
        fish_name,
        quantity,
        price,
    ):
        created_at = self.get_today_date()
        total = quantity * price

        with self.connect() as connection:
            cursor = connection.cursor()

            cursor.execute(
                """
                INSERT INTO fish_catches (
                    fish_name,
                    quantity,
                    price,
                    total,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    fish_name,
                    quantity,
                    price,
                    total,
                    created_at,
                ),
            )

            cursor.execute(
                """
                INSERT INTO transactions (
                    category,
                    transaction_type,
                    amount,
                    description,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    "Рыбалка",
                    "income",
                    total,
                    f"{fish_name}: {quantity} шт. × {price:,.0f} $",
                    created_at,
                ),
            )

            connection.commit()

    def get_all_fish_catches(self):
        with self.connect() as connection:
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT
                    id,
                    fish_name,
                    quantity,
                    price,
                    total,
                    created_at
                FROM fish_catches
                ORDER BY id DESC
                """
            )

            return cursor.fetchall()

    def get_recent_fish_catches(self, limit=10):
        with self.connect() as connection:
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT
                    id,
                    fish_name,
                    quantity,
                    price,
                    total,
                    created_at
                FROM fish_catches
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            )

            return cursor.fetchall()

    def get_today_fishing_income(self):
        today = self.get_today_date()

        with self.connect() as connection:
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT COALESCE(SUM(total), 0)
                FROM fish_catches
                WHERE created_at = ?
                """,
                (today,),
            )

            result = cursor.fetchone()

        return result[0]

    def get_today_fish_quantity(self):
        today = self.get_today_date()

        with self.connect() as connection:
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT COALESCE(SUM(quantity), 0)
                FROM fish_catches
                WHERE created_at = ?
                """,
                (today,),
            )

            result = cursor.fetchone()

        return result[0]

    def get_fishing_statistics(self):
        with self.connect() as connection:
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT
                    fish_name,
                    COALESCE(SUM(quantity), 0) AS total_quantity,
                    COALESCE(SUM(total), 0) AS total_income,
                    COALESCE(AVG(price), 0) AS average_price
                FROM fish_catches
                GROUP BY fish_name
                ORDER BY total_income DESC
                """
            )

            return cursor.fetchall()

    def delete_fish_catch(self, catch_id):
        with self.connect() as connection:
            cursor = connection.cursor()

            cursor.execute(
                """
                DELETE FROM fish_catches
                WHERE id = ?
                """,
                (catch_id,),
            )

            connection.commit()