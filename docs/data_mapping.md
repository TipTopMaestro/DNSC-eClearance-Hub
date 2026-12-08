Registrar mapping

Source field	    Target field	    Transformation	            Reject condition
student_id	        student_id	        Trim and validate	        Invalid YYYY-NNNNN format
first_name	        full_name	        Merge	                    Invalid name
middle_initial	    full_name	        Normalize and merge	        Invalid initial
last_name	        full_name	        Merge	                    Invalid name
program_code	    program	            Lookup and normalize	    Unknown code
program_name	    Program validation	Cross-check code and name	Inconsistent program
year_level	        year_level	        Validate integer	        Outside 1–4
email	            email	            Trim and encrypt at rest	Invalid email
status	            enrollment_status	Normalize	                Unsupported status

Registrar program conversion:
Registrar code	    Hub code
IT	                BSIT
IS	                BSIS
AGRI	            BSA
CRIM	            BSCRIM
EDMATH	            BSED-MATH

Library mapping

Source field	    Target or use	        Transformation	                Reject condition
borrower@card	    Validation only	        Validate card number	        Invalid LIB-NNNN format
studentNo	        student_id	            Trim and match masterlist	    Invalid, duplicate or unknown ID
name	            Validation only	        Validate source name	        Invalid name format
program	            Validation only	        Normalize and allow-list	    Unknown program
yearLevel	        Validation only	        Validate integer	            Outside 1–4
email	            Validation only	        Validate format	                Invalid email
lastBorrowed	    Validation only	        Parse MM/DD/YYYY	            Impossible or malformed date
unreturnedBooks	    Status calculation	    Convert to integer	            Negative or invalid count
unpaidFines	        Status calculation	    Convert to Decimal	            Negative or invalid amount

Accounting mapping

Source field	    Target field	        Rule	                        Reject condition
StudentNo	        student_id	            Trim and match masterlist	    Invalid, duplicate or unknown ID
Name	            Validation only	        Validate source name	        Invalid name format
Term	            Period validation	    Validate academic term	        Invalid or mismatched term
Assessed	        Financial validation	Convert to Decimal	            Invalid amount
Paid	            Financial validation	Convert to Decimal	            Invalid amount or overpayment
Balance	            Status calculation	    Convert to Decimal	            Invalid or inconsistent amount
LastPaymentDate	    Validation only	        Parse YYYY-MM-DD	            Invalid date; empty permitted

Common clearance schema
```
{
    "student_id": "2026-29417",
    "period_id": 1,
    "office": "ACCOUNTING",
    "status": "HOLD",
    "reason": "Outstanding balance: PHP 1500.00"
}
```
Applying all transformation rules from the module

Transformation	    Application in our Hub
Rename	            student_no → student_id
Split	            Separate first and last names if required by a source contract
Merge	            Combine unpaid fines and unreturned books into one reason
Change              case / trim	Normalize program codes and surrounding whitespace
Lookup	            Map program codes to program names
Reformat	        Convert agreed source dates to ISO 8601
Convert type	    Convert "3" to integer 3
Default value	    Missing clearance record defaults to HOLD with a reason
Calculate	        Determine office and overall clearance status
Drop	            Exclude unnecessary personal fields from reports