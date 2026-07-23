"""Company database for HireSense AI."""

from typing import Dict, Any

# 75+ Companies covering requested categories
COMPANIES: Dict[str, Dict[str, Any]] = {
    # === PRODUCT ===
    "Google": {"name": "Google", "industry": "Product", "type": "MNC", "difficulty": "Hard", "technical_focus": ["DSA", "System Design"]},
    "Microsoft": {"name": "Microsoft", "industry": "Product", "type": "MNC", "difficulty": "Hard", "technical_focus": ["DSA", "System Design", "OOP"]},
    "Amazon": {"name": "Amazon", "industry": "Product", "type": "MNC", "difficulty": "Hard", "technical_focus": ["DSA", "System Design", "Leadership Principles"]},
    "Apple": {"name": "Apple", "industry": "Product", "type": "MNC", "difficulty": "Hard", "technical_focus": ["OS", "Algorithms", "System Design"]},
    "Meta": {"name": "Meta", "industry": "Product", "type": "MNC", "difficulty": "Hard", "technical_focus": ["Algorithms", "Scale", "Frontend/Backend"]},
    "Netflix": {"name": "Netflix", "industry": "Product", "type": "MNC", "difficulty": "Hard", "technical_focus": ["Microservices", "Culture", "Algorithms"]},
    "NVIDIA": {"name": "NVIDIA", "industry": "Product", "type": "MNC", "difficulty": "Hard", "technical_focus": ["C++", "OS", "System Architecture"]},
    "Oracle": {"name": "Oracle", "industry": "Product", "type": "MNC", "difficulty": "Medium-Hard", "technical_focus": ["Java", "SQL", "System Design"]},
    "Adobe": {"name": "Adobe", "industry": "Product", "type": "MNC", "difficulty": "Medium-Hard", "technical_focus": ["C++", "Java", "DSA"]},
    "Salesforce": {"name": "Salesforce", "industry": "Product", "type": "MNC", "difficulty": "Medium-Hard", "technical_focus": ["Java", "OOP", "System Design"]},
    "ServiceNow": {"name": "ServiceNow", "industry": "Product", "type": "MNC", "difficulty": "Medium", "technical_focus": ["Java", "JavaScript", "Algorithms"]},
    "PayPal": {"name": "PayPal", "industry": "Product", "type": "MNC", "difficulty": "Medium-Hard", "technical_focus": ["Java", "System Design", "Security"]},
    "Uber": {"name": "Uber", "industry": "Product", "type": "MNC", "difficulty": "Hard", "technical_focus": ["System Design", "DSA", "Microservices"]},
    "Airbnb": {"name": "Airbnb", "industry": "Product", "type": "MNC", "difficulty": "Hard", "technical_focus": ["Frontend", "Backend", "System Design", "Core Values"]},
    "Atlassian": {"name": "Atlassian", "industry": "Product", "type": "MNC", "difficulty": "Hard", "technical_focus": ["System Design", "Values", "DSA"]},
    "VMware": {"name": "VMware", "industry": "Product", "type": "MNC", "difficulty": "Medium-Hard", "technical_focus": ["OS", "Virtualization", "DSA"]},
    "Intuit": {"name": "Intuit", "industry": "Product", "type": "MNC", "difficulty": "Medium", "technical_focus": ["DSA", "OOP", "System Design"]},
    "Splunk": {"name": "Splunk", "industry": "Product", "type": "MNC", "difficulty": "Medium-Hard", "technical_focus": ["Algorithms", "System Design"]},
    "Databricks": {"name": "Databricks", "industry": "Product", "type": "MNC", "difficulty": "Hard", "technical_focus": ["Systems", "Spark", "Algorithms"]},
    "Snowflake": {"name": "Snowflake", "industry": "Product", "type": "MNC", "difficulty": "Hard", "technical_focus": ["Databases", "Systems", "C++"]},
    
    # === INDIAN PRODUCT ===
    "Zoho": {"name": "Zoho", "industry": "Product (Indian)", "type": "Product", "difficulty": "Medium", "technical_focus": ["C", "C++", "Java", "Logical Puzzles"]},
    "Freshworks": {"name": "Freshworks", "industry": "Product (Indian)", "type": "Product", "difficulty": "Medium", "technical_focus": ["Ruby", "JavaScript", "System Design"]},
    "Razorpay": {"name": "Razorpay", "industry": "Product (Indian)", "type": "Product", "difficulty": "Medium-Hard", "technical_focus": ["PHP", "Go", "DSA", "System Design"]},
    "CRED": {"name": "CRED", "industry": "Product (Indian)", "type": "Product", "difficulty": "Medium-Hard", "technical_focus": ["Backend", "Frontend", "System Design", "Java"]},
    "BrowserStack": {"name": "BrowserStack", "industry": "Product (Indian)", "type": "Product", "difficulty": "Medium-Hard", "technical_focus": ["DSA", "OS", "System Design"]},
    "Chargebee": {"name": "Chargebee", "industry": "Product (Indian)", "type": "Product", "difficulty": "Medium", "technical_focus": ["Java", "DSA", "System Design"]},
    "Postman": {"name": "Postman", "industry": "Product (Indian)", "type": "Product", "difficulty": "Medium-Hard", "technical_focus": ["JavaScript", "Node.js", "System Design"]},
    "Kissflow": {"name": "Kissflow", "industry": "Product (Indian)", "type": "Product", "difficulty": "Medium", "technical_focus": ["Python", "DSA", "Problem Solving"]},
    "Ola": {"name": "Ola", "industry": "Product (Indian)", "type": "Product", "difficulty": "Medium-Hard", "technical_focus": ["Java", "System Design"]},
    "Oyo": {"name": "Oyo", "industry": "Product (Indian)", "type": "Product", "difficulty": "Medium", "technical_focus": ["Java", "DSA"]},
    "Paytm": {"name": "Paytm", "industry": "Product (Indian)", "type": "Product", "difficulty": "Medium", "technical_focus": ["Java", "Node.js", "System Design"]},
    "MakeMyTrip": {"name": "MakeMyTrip", "industry": "Product (Indian)", "type": "Product", "difficulty": "Medium", "technical_focus": ["Java", "DSA"]},

    # === SERVICE ===
    "TCS": {"name": "TCS", "industry": "IT Services", "type": "Service", "difficulty": "Easy-Medium", "technical_focus": ["Java", "Python", "SQL", "Aptitude", "Core Fundamentals"]},
    "Infosys": {"name": "Infosys", "industry": "IT Services", "type": "Service", "difficulty": "Easy-Medium", "technical_focus": ["Aptitude", "Java", "Python", "DBMS", "OS"]},
    "Wipro": {"name": "Wipro", "industry": "IT Services", "type": "Service", "difficulty": "Easy-Medium", "technical_focus": ["Aptitude", "Java", "C++", "DBMS"]},
    "HCL": {"name": "HCL", "industry": "IT Services", "type": "Service", "difficulty": "Easy-Medium", "technical_focus": ["Aptitude", "C", "C++", "Java", "SQL"]},
    "Cognizant": {"name": "Cognizant", "industry": "IT Services", "type": "Service", "difficulty": "Easy-Medium", "technical_focus": ["Aptitude", "Automata Fix", "Java", "SQL"]},
    "Capgemini": {"name": "Capgemini", "industry": "IT Services", "type": "Service", "difficulty": "Easy-Medium", "technical_focus": ["Aptitude", "Pseudo Code", "Java", "DBMS"]},
    "Accenture": {"name": "Accenture", "industry": "IT Services", "type": "Service", "difficulty": "Medium", "technical_focus": ["Aptitude", "Verbal", "Coding", "Cloud Basics"]},
    "Tech Mahindra": {"name": "Tech Mahindra", "industry": "IT Services", "type": "Service", "difficulty": "Easy-Medium", "technical_focus": ["Aptitude", "Essay Writing", "Java", "SQL"]},
    "LTIMindtree": {"name": "LTIMindtree", "industry": "IT Services", "type": "Service", "difficulty": "Medium", "technical_focus": ["Aptitude", "Java", "DSA", "SQL"]},
    "Hexaware": {"name": "Hexaware", "industry": "IT Services", "type": "Service", "difficulty": "Easy-Medium", "technical_focus": ["Aptitude", "Java", "SQL", "Communication"]},
    "Mphasis": {"name": "Mphasis", "industry": "IT Services", "type": "Service", "difficulty": "Easy-Medium", "technical_focus": ["Aptitude", "Programming Logic", "DBMS"]},
    "CGI": {"name": "CGI", "industry": "IT Services", "type": "Service", "difficulty": "Medium", "technical_focus": ["Aptitude", "Java", "SQL", "Problem Solving"]},
    "DXC": {"name": "DXC", "industry": "IT Services", "type": "Service", "difficulty": "Easy-Medium", "technical_focus": ["Aptitude", "Computer Fundamentals", "Coding"]},
    "UST": {"name": "UST", "industry": "IT Services", "type": "Service", "difficulty": "Easy-Medium", "technical_focus": ["Aptitude", "Java", "SQL"]},
    "Virtusa": {"name": "Virtusa", "industry": "IT Services", "type": "Service", "difficulty": "Medium", "technical_focus": ["Java", "Spring Boot", "Coding"]},
    "NTT DATA": {"name": "NTT DATA", "industry": "IT Services", "type": "Service", "difficulty": "Easy-Medium", "technical_focus": ["Aptitude", "Java", "SQL"]},
    "IBM": {"name": "IBM", "industry": "IT Services", "type": "Service", "difficulty": "Medium", "technical_focus": ["Cognitive Assessment", "Java", "Cloud"]},

    # === CONSULTING ===
    "Deloitte": {"name": "Deloitte", "industry": "Consulting", "type": "Service/Consulting", "difficulty": "Medium", "technical_focus": ["Aptitude", "Case Study", "SQL", "Java/Python"]},
    "EY": {"name": "EY", "industry": "Consulting", "type": "Service/Consulting", "difficulty": "Medium", "technical_focus": ["Aptitude", "SQL", "Data Analytics", "Case Study"]},
    "PwC": {"name": "PwC", "industry": "Consulting", "type": "Service/Consulting", "difficulty": "Medium", "technical_focus": ["SQL", "Business Logic", "Data Analysis"]},
    "KPMG": {"name": "KPMG", "industry": "Consulting", "type": "Service/Consulting", "difficulty": "Medium", "technical_focus": ["SQL", "Analytics", "Case Study"]},
    "McKinsey": {"name": "McKinsey", "industry": "Consulting", "type": "Consulting", "difficulty": "Hard", "technical_focus": ["Case Interviews", "Problem Solving"]},
    "BCG": {"name": "BCG", "industry": "Consulting", "type": "Consulting", "difficulty": "Hard", "technical_focus": ["Case Interviews", "Business Strategy"]},
    "Bain": {"name": "Bain & Company", "industry": "Consulting", "type": "Consulting", "difficulty": "Hard", "technical_focus": ["Case Interviews", "Analytics"]},

    # === NETWORKING / HARDWARE ===
    "Nokia": {"name": "Nokia", "industry": "Telecom/Hardware", "type": "Product", "difficulty": "Medium", "technical_focus": ["C++", "Networking (TCP/IP)", "OS"]},
    "Cisco": {"name": "Cisco", "industry": "Networking", "type": "Product", "difficulty": "Medium-Hard", "technical_focus": ["Computer Networks", "C++", "Python", "OS"]},
    "Qualcomm": {"name": "Qualcomm", "industry": "Semiconductor", "type": "Product", "difficulty": "Hard", "technical_focus": ["C", "C++", "OS", "Computer Architecture"]},
    "Intel": {"name": "Intel", "industry": "Semiconductor", "type": "Product", "difficulty": "Hard", "technical_focus": ["C", "C++", "Architecture", "Digital Logic"]},
    "AMD": {"name": "AMD", "industry": "Semiconductor", "type": "Product", "difficulty": "Hard", "technical_focus": ["C++", "Architecture", "VLSI"]},
    "Broadcom": {"name": "Broadcom", "industry": "Semiconductor", "type": "Product", "difficulty": "Hard", "technical_focus": ["C", "C++", "Networking", "Architecture"]},
    "Bosch": {"name": "Bosch", "industry": "Automotive/Hardware", "type": "Product", "difficulty": "Medium", "technical_focus": ["C", "C++", "Embedded Systems", "IoT"]},
    "Siemens": {"name": "Siemens", "industry": "Manufacturing/Tech", "type": "Product", "difficulty": "Medium", "technical_focus": ["C++", "Java", "Automation"]},
    "Schneider Electric": {"name": "Schneider Electric", "industry": "Energy/Tech", "type": "Product", "difficulty": "Medium", "technical_focus": ["Java", "C++", "IoT"]},
    "Philips": {"name": "Philips", "industry": "Healthcare/Tech", "type": "Product", "difficulty": "Medium", "technical_focus": ["C++", "Java", "Algorithms"]},
    "Ford": {"name": "Ford", "industry": "Automotive", "type": "Product", "difficulty": "Medium", "technical_focus": ["Java", "C++", "Data Structures"]},
    "Samsung": {"name": "Samsung", "industry": "Hardware/Software", "type": "Product", "difficulty": "Hard", "technical_focus": ["Competitive Programming", "C++", "Java"]},

    # === ANALYTICS ===
    "Mu Sigma": {"name": "Mu Sigma", "industry": "Analytics", "type": "Service", "difficulty": "Medium", "technical_focus": ["Aptitude", "Puzzles", "SQL", "Statistics"]},
    "Fractal Analytics": {"name": "Fractal Analytics", "industry": "Analytics", "type": "Service", "difficulty": "Medium-Hard", "technical_focus": ["Python", "SQL", "Machine Learning", "Math"]},
    "Tiger Analytics": {"name": "Tiger Analytics", "industry": "Analytics", "type": "Service", "difficulty": "Medium-Hard", "technical_focus": ["Python", "SQL", "Data Science"]},
    "TigerGraph": {"name": "TigerGraph", "industry": "Analytics", "type": "Product", "difficulty": "Hard", "technical_focus": ["C++", "Graph Databases", "Algorithms"]},
    "EXL": {"name": "EXL", "industry": "Analytics", "type": "Service", "difficulty": "Medium", "technical_focus": ["SQL", "Aptitude", "Python"]},
    "ZS Associates": {"name": "ZS Associates", "industry": "Analytics/Consulting", "type": "Consulting", "difficulty": "Medium", "technical_focus": ["Case Study", "Guesstimates", "SQL", "Python"]},
    "LatentView": {"name": "LatentView", "industry": "Analytics", "type": "Service", "difficulty": "Medium", "technical_focus": ["SQL", "Python", "Statistics"]},

    # === STARTUPS ===
    "Swiggy": {"name": "Swiggy", "industry": "Startup/Product", "type": "Startup", "difficulty": "Hard", "technical_focus": ["Java", "Go", "DSA", "System Design"]},
    "Zomato": {"name": "Zomato", "industry": "Startup/Product", "type": "Startup", "difficulty": "Hard", "technical_focus": ["DSA", "System Design", "Backend"]},
    "PhonePe": {"name": "PhonePe", "industry": "Startup/Product", "type": "Startup", "difficulty": "Hard", "technical_focus": ["Java", "DSA", "System Design"]},
    "Flipkart": {"name": "Flipkart", "industry": "Startup/Product", "type": "Startup", "difficulty": "Hard", "technical_focus": ["Machine Coding", "DSA", "System Design", "Java"]},
    "Meesho": {"name": "Meesho", "industry": "Startup/Product", "type": "Startup", "difficulty": "Hard", "technical_focus": ["Java", "DSA", "System Design"]},
    "Groww": {"name": "Groww", "industry": "Startup/Product", "type": "Startup", "difficulty": "Medium-Hard", "technical_focus": ["Java", "Spring Boot", "DSA", "System Design"]},
    "Dream11": {"name": "Dream11", "industry": "Startup/Product", "type": "Startup", "difficulty": "Hard", "technical_focus": ["Java", "System Design", "Scale"]},
    "ShareChat": {"name": "ShareChat", "industry": "Startup/Product", "type": "Startup", "difficulty": "Hard", "technical_focus": ["System Design", "DSA", "Node.js/Go"]},
    "Unacademy": {"name": "Unacademy", "industry": "Startup/Product", "type": "Startup", "difficulty": "Medium-Hard", "technical_focus": ["DSA", "Backend Systems"]},
    "Zerodha": {"name": "Zerodha", "industry": "Startup/Product", "type": "Startup", "difficulty": "Hard", "technical_focus": ["Go", "Python", "Systems", "Open Source"]},
}

def get_company_profile(company_name: str) -> dict:
    """Get company profile or default to Custom AI Interview."""
    company_name = str(company_name).strip()
    
    # Try exact match first
    if company_name in COMPANIES:
        return COMPANIES[company_name]
    
    # Try case-insensitive match
    for k, v in COMPANIES.items():
        if k.lower() == company_name.lower():
            return v
            
    # Default custom profile
    return {
        "name": "Custom AI Interview",
        "industry": "General",
        "type": "Custom",
        "difficulty": "Adaptive",
        "technical_focus": ["Resume Specific"],
        "description": "A custom AI interview tailored strictly to your uploaded resume and target role."
    }

def get_all_company_names() -> list[str]:
    return sorted(list(COMPANIES.keys()))
