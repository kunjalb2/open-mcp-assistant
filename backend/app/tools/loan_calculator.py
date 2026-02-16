"""Home Loan Interest Calculator tool for MCP chat application."""

from app.tools.base import BaseTool


class HomeLoanCalculatorTool(BaseTool):
    """Home loan interest calculator tool using standard amortization formula."""

    @property
    def name(self) -> str:
        return "calculate_home_loan"

    @property
    def description(self) -> str:
        return "Calculate home loan interest, monthly payment (EMI), and total payment. Provide loan amount, loan term in years, and annual interest rate."

    @property
    def input_schema(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "loan_amount": {
                    "type": "number",
                    "description": "The principal loan amount, e.g. 500000 for $500,000",
                },
                "years": {
                    "type": "number",
                    "description": "The loan term in years, e.g. 30 for a 30-year mortgage",
                },
                "interest_rate": {
                    "type": "number",
                    "description": "The annual interest rate as a percentage, e.g. 6.5 for 6.5%",
                },
            },
            "required": ["loan_amount", "years", "interest_rate"],
        }

    @property
    def requires_approval(self) -> bool:
        """This tool requires human approval."""
        return False

    async def execute(
        self, loan_amount: float, years: float, interest_rate: float, **kwargs
    ) -> dict:
        """Calculate home loan details using standard amortization formula.

        Args:
            loan_amount: The principal loan amount
            years: Loan term in years
            interest_rate: Annual interest rate percentage

        Returns:
            Loan calculation details with EMI, total interest, and total payment
        """
        # Convert to monthly values
        principal = float(loan_amount)
        monthly_rate = float(interest_rate) / 12 / 100  # Annual rate to monthly decimal
        months = int(years * 12)

        # Calculate EMI using the standard amortization formula
        # EMI = [P x R x (1+R)^N] / [(1+R)^N - 1]
        if monthly_rate == 0:
            # Handle zero interest case
            monthly_payment = principal / months
        else:
            factor = (1 + monthly_rate) ** months
            monthly_payment = (principal * monthly_rate * factor) / (factor - 1)

        total_payment = monthly_payment * months
        total_interest = total_payment - principal

        # Format the results
        return {
            "loan_amount": principal,
            "loan_amount_formatted": f"${principal:,.2f}",
            "loan_term_years": years,
            "loan_term_months": months,
            "annual_interest_rate": interest_rate,
            "monthly_interest_rate": monthly_rate * 100,
            "monthly_payment": round(monthly_payment, 2),
            "monthly_payment_formatted": f"${round(monthly_payment, 2):,.2f}",
            "total_payment": round(total_payment, 2),
            "total_payment_formatted": f"${round(total_payment, 2):,.2f}",
            "total_interest": round(total_interest, 2),
            "total_interest_formatted": f"${round(total_interest, 2):,.2f}",
            "description": (
                f"For a {years}-year home loan of ${principal:,.2f} at {interest_rate}% interest rate:\n"
                f"• Monthly Payment (EMI): ${round(monthly_payment, 2):,.2f}\n"
                f"• Total Interest: ${round(total_interest, 2):,.2f}\n"
                f"• Total Amount Payable: ${round(total_payment, 2):,.2f}"
            ),
        }
