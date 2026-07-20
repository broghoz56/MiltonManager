class TruckingRepository:
    def add_trucking_route(
        self,
        route_name,
        distance,
        income,
        fuel_cost,
    ):
        route_name = route_name.strip()
        distance = int(distance)
        income = float(income)
        fuel_cost = float(fuel_cost)

        if not route_name:
            raise ValueError("Укажите название маршрута.")

        if distance < 0:
            raise ValueError("Расстояние не может быть отрицательным.")

        if income < 0:
            raise ValueError("Доход не может быть отрицательным.")

        if fuel_cost < 0:
            raise ValueError("Расходы на топливо не могут быть отрицательными.")

        profit = income - fuel_cost
        created_at = self.get_today_date()

        with self.connect() as connection:
            cursor = connection.cursor()

            cursor.execute(
                """
                INSERT INTO trucking_routes (
                    route_name,
                    distance,
                    income,
                    fuel_cost,
                    profit,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    route_name,
                    distance,
                    income,
                    fuel_cost,
                    profit,
                    created_at,
                ),
            )

            route_id = cursor.lastrowid

            if profit >= 0:
                transaction_type = "Доход"
                transaction_amount = profit
            else:
                transaction_type = "Расход"
                transaction_amount = abs(profit)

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
                    "Дальнобой",
                    transaction_type,
                    transaction_amount,
                    f"Рейс: {route_name}",
                    created_at,
                ),
            )

            connection.commit()

        return route_id

    def get_trucking_routes(self, limit=None):
        query = """
            SELECT
                id,
                route_name,
                distance,
                income,
                fuel_cost,
                profit,
                created_at
            FROM trucking_routes
            ORDER BY id DESC
        """

        parameters = ()

        if limit is not None:
            query += " LIMIT ?"
            parameters = (int(limit),)

        with self.connect() as connection:
            cursor = connection.cursor()
            cursor.execute(query, parameters)

            rows = cursor.fetchall()

        return rows

    def get_trucking_route_by_id(self, route_id):
        with self.connect() as connection:
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT
                    id,
                    route_name,
                    distance,
                    income,
                    fuel_cost,
                    profit,
                    created_at
                FROM trucking_routes
                WHERE id = ?
                """,
                (route_id,),
            )

            return cursor.fetchone()

    def delete_trucking_route(self, route_id):
        route = self.get_trucking_route_by_id(route_id)

        if route is None:
            return False

        route_name = route[1]

        with self.connect() as connection:
            cursor = connection.cursor()

            cursor.execute(
                """
                DELETE FROM trucking_routes
                WHERE id = ?
                """,
                (route_id,),
            )

            cursor.execute(
                """
                DELETE FROM transactions
                WHERE category = ?
                  AND description = ?
                  AND created_at = ?
                """,
                (
                    "Дальнобой",
                    f"Рейс: {route_name}",
                    route[6],
                ),
            )

            connection.commit()

        return True

    def get_trucking_statistics(self):
        with self.connect() as connection:
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT
                    COUNT(*),
                    COALESCE(SUM(distance), 0),
                    COALESCE(SUM(income), 0),
                    COALESCE(SUM(fuel_cost), 0),
                    COALESCE(SUM(profit), 0),
                    COALESCE(AVG(profit), 0)
                FROM trucking_routes
                """
            )

            row = cursor.fetchone()

        return {
            "routes_count": row[0],
            "total_distance": row[1],
            "total_income": row[2],
            "total_fuel_cost": row[3],
            "total_profit": row[4],
            "average_profit": row[5],
        }

    def get_today_trucking_profit(self):
        today = self.get_today_date()

        with self.connect() as connection:
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT COALESCE(SUM(profit), 0)
                FROM trucking_routes
                WHERE created_at = ?
                """,
                (today,),
            )

            result = cursor.fetchone()

        return result[0]

    def clear_trucking_routes(self):
        with self.connect() as connection:
            cursor = connection.cursor()

            cursor.execute(
                """
                DELETE FROM transactions
                WHERE category = ?
                """,
                ("Дальнобой",),
            )

            cursor.execute("DELETE FROM trucking_routes")

            connection.commit()