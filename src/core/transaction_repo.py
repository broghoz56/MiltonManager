from datetime import date, timedelta


class TransactionRepository:
    def add_transaction(
        self,
        category,
        transaction_type,
        amount,
        description="",
        source="manual",
    ):
        created_at = self.get_today_date()

        with self.connect() as connection:
            cursor = connection.cursor()

            cursor.execute(
                """
                INSERT INTO transactions (
                    category,
                    transaction_type,
                    amount,
                    description,
                    created_at,
                    source
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    category,
                    transaction_type,
                    amount,
                    description,
                    created_at,
                    source,
                ),
            )

            connection.commit()
            return cursor.lastrowid

    def get_today_income(self):
        today = self.get_today_date()
        return self._get_sum_by_type("income", today, today)

    def get_today_expenses(self):
        today = self.get_today_date()
        return self._get_sum_by_type("expense", today, today)

    def get_today_profit(self):
        return self.get_today_income() - self.get_today_expenses()

    def get_balance(self):
        with self.connect() as connection:
            cursor = connection.cursor()
            cursor.execute(
                """
                SELECT COALESCE(
                    SUM(
                        CASE
                            WHEN transaction_type = 'income' THEN amount
                            WHEN transaction_type = 'expense' THEN -amount
                            ELSE 0
                        END
                    ),
                    0
                )
                FROM transactions
                """
            )
            result = cursor.fetchone()

        return result[0]

    def get_total_income(self):
        return self._get_sum_by_type("income")

    def get_total_expenses(self):
        return self._get_sum_by_type("expense")

    def get_recent_transactions(self, limit=5):
        with self.connect() as connection:
            cursor = connection.cursor()
            cursor.execute(
                """
                SELECT id, category, transaction_type, amount,
                       description, created_at, source
                FROM transactions
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            )
            return cursor.fetchall()

    def get_all_transactions(self):
        with self.connect() as connection:
            cursor = connection.cursor()
            cursor.execute(
                """
                SELECT id, category, transaction_type, amount,
                       description, created_at, source
                FROM transactions
                ORDER BY id DESC
                """
            )
            return cursor.fetchall()

    def delete_transaction(self, transaction_id):
        with self.connect() as connection:
            cursor = connection.cursor()
            cursor.execute(
                "DELETE FROM transactions WHERE id = ?",
                (transaction_id,),
            )
            connection.commit()

    def get_transaction_count(self):
        return self._get_count()

    def get_income_count(self):
        return self._get_count("income")

    def get_expense_count(self):
        return self._get_count("expense")

    def get_average_income(self):
        return self._get_average("income")

    def get_average_expense(self):
        return self._get_average("expense")

    def get_category_statistics(self):
        return self.get_category_statistics_for_period()

    def get_best_category(self):
        statistics = self.get_category_statistics()
        return self._category_row_to_dict(statistics[0]) if statistics else None

    def get_analytics_summary(self, start_date=None, end_date=None):
        where_sql, params = self._build_date_filter(start_date, end_date)

        with self.connect() as connection:
            cursor = connection.cursor()
            cursor.execute(
                f"""
                SELECT
                    COALESCE(SUM(CASE WHEN transaction_type = 'income' THEN amount ELSE 0 END), 0),
                    COALESCE(SUM(CASE WHEN transaction_type = 'expense' THEN amount ELSE 0 END), 0),
                    COUNT(*),
                    SUM(CASE WHEN transaction_type = 'income' THEN 1 ELSE 0 END),
                    SUM(CASE WHEN transaction_type = 'expense' THEN 1 ELSE 0 END),
                    COALESCE(AVG(CASE WHEN transaction_type = 'income' THEN amount END), 0),
                    COALESCE(AVG(CASE WHEN transaction_type = 'expense' THEN amount END), 0)
                FROM transactions
                {where_sql}
                """,
                params,
            )
            row = cursor.fetchone()

        income = row[0] or 0
        expenses = row[1] or 0
        return {
            "income": income,
            "expenses": expenses,
            "profit": income - expenses,
            "operation_count": row[2] or 0,
            "income_count": row[3] or 0,
            "expense_count": row[4] or 0,
            "average_income": row[5] or 0,
            "average_expense": row[6] or 0,
        }

    def get_category_statistics_for_period(self, start_date=None, end_date=None):
        where_sql, params = self._build_date_filter(start_date, end_date)

        with self.connect() as connection:
            cursor = connection.cursor()
            cursor.execute(
                f"""
                SELECT
                    category,
                    COALESCE(SUM(CASE WHEN transaction_type = 'income' THEN amount ELSE 0 END), 0) AS income,
                    COALESCE(SUM(CASE WHEN transaction_type = 'expense' THEN amount ELSE 0 END), 0) AS expenses,
                    COUNT(*) AS operation_count
                FROM transactions
                {where_sql}
                GROUP BY category
                ORDER BY income - expenses DESC, category ASC
                """,
                params,
            )
            return cursor.fetchall()

    def get_best_category_for_period(self, start_date=None, end_date=None):
        statistics = self.get_category_statistics_for_period(start_date, end_date)
        return self._category_row_to_dict(statistics[0]) if statistics else None

    def get_daily_analytics(self, start_date=None, end_date=None):
        where_sql, params = self._build_date_filter(start_date, end_date)

        with self.connect() as connection:
            cursor = connection.cursor()
            cursor.execute(
                f"""
                SELECT
                    created_at,
                    COALESCE(SUM(CASE WHEN transaction_type = 'income' THEN amount ELSE 0 END), 0),
                    COALESCE(SUM(CASE WHEN transaction_type = 'expense' THEN amount ELSE 0 END), 0)
                FROM transactions
                {where_sql}
                GROUP BY created_at
                ORDER BY created_at ASC
                """,
                params,
            )
            return cursor.fetchall()

    @staticmethod
    def get_period_dates(period_name):
        today = date.today()
        periods = {
            "Сегодня": today,
            "7 дней": today - timedelta(days=6),
            "30 дней": today - timedelta(days=29),
        }
        start = periods.get(period_name)
        return (
            start.isoformat() if start else None,
            today.isoformat() if start else None,
        )

    def _get_sum_by_type(self, transaction_type, start_date=None, end_date=None):
        where_sql, params = self._build_date_filter(start_date, end_date)
        prefix = "WHERE" if not where_sql else "AND"

        with self.connect() as connection:
            cursor = connection.cursor()
            cursor.execute(
                f"""
                SELECT COALESCE(SUM(amount), 0)
                FROM transactions
                {where_sql}
                {prefix} transaction_type = ?
                """,
                (*params, transaction_type),
            )
            result = cursor.fetchone()

        return result[0]

    def _get_count(self, transaction_type=None):
        with self.connect() as connection:
            cursor = connection.cursor()
            if transaction_type is None:
                cursor.execute("SELECT COUNT(*) FROM transactions")
            else:
                cursor.execute(
                    "SELECT COUNT(*) FROM transactions WHERE transaction_type = ?",
                    (transaction_type,),
                )
            result = cursor.fetchone()
        return result[0]

    def _get_average(self, transaction_type):
        with self.connect() as connection:
            cursor = connection.cursor()
            cursor.execute(
                """
                SELECT COALESCE(AVG(amount), 0)
                FROM transactions
                WHERE transaction_type = ?
                """,
                (transaction_type,),
            )
            result = cursor.fetchone()
        return result[0]

    @staticmethod
    def _build_date_filter(start_date=None, end_date=None):
        conditions = []
        params = []

        if start_date:
            conditions.append("created_at >= ?")
            params.append(start_date)
        if end_date:
            conditions.append("created_at <= ?")
            params.append(end_date)

        if not conditions:
            return "", tuple()

        return "WHERE " + " AND ".join(conditions), tuple(params)

    @staticmethod
    def _category_row_to_dict(row):
        return {
            "category": row[0],
            "income": row[1],
            "expenses": row[2],
            "profit": row[1] - row[2],
            "operation_count": row[3],
        }
