"""
car_models.py — comprehensive brand → models mapping.
Import CAR_MODELS in app.py and pass it to the template.
"""

CAR_MODELS: dict[str, list[str]] = {
    "BYD":[
        "F0", "F3", "F6", "G3", "G6", "S6", "Tang", "Song", "Yuan"
    ],
    "Chery":[
        "QQ", "Tiggo", "Arrizo", "Fulwin", "Arrizo 5", "Arrizo 7", "Tiggo 1", "Tiggo 2", "Tiggo 3", "Tiggo 5", "Tiggo 7"
    ],
    "Geely":[
        "Emgrand", "Atlas", "Coolray", "Panda", "Okavango", "Xingyue", "Preface", "Emgrand X7", "Emgrand X3"
    ],
    "Great Wall":[
        "Haval H2", "Haval H6", "Haval H9", "Wingle 5", "Wingle 7", "Poer", "Coolbear", "C30", "C50"
    ],
    "Toyota": [
        "Aygo", "Yaris", "Corolla", "Camry", "Prius", "C-HR", "RAV4",
        "Land Cruiser", "Hilux", "Auris", "Avensis", "Verso", "Fortuner",
        "Rush", "Alphard", "Vios", "Supra",
    ],
    "BMW": [
        "116i", "118i", "120i", "316i", "318i", "320i", "328i", "330i",
        "418i", "420i", "428i", "520i", "528i", "530i", "540i",
        "X1", "X3", "X5", "X6", "M3", "M5", "Z4",
    ],
    "Peugeot": [
        "107", "108", "205", "206", "207", "208", "301", "307", "308",
        "408", "508", "2008", "3008", "5008", "Partner", "Boxer",
    ],
    "Renault": [
        "Clio", "Twingo", "Sandero", "Logan", "Megane", "Scenic",
        "Kadjar", "Captur", "Duster", "Fluence", "Laguna", "Talisman",
        "Kangoo", "Trafic", "Master",
    ],
  
    "Suzuki": [
        "Celerio", 
        "Dzire", 
        "Swift", 
        "Baleno", 
        "Vitara", 
        "Jimny", 
        "S-Cross", 
        "Ignis", 
        "Alto", 
        "Ertiga", 
        "XL6",
        "Ciaz",
        "Grand Vitara"
    ],
    "Citroen": [
        "C1", "C3", "C4", "C5", "C6", "C8", "Berlingo", "Jumpy",
        "Spacetourer", "Dispatch", "E-Berlingo", "E-Jumpy",
    ]
    ,
    "Opel": [
        "Adam", "Agila", "Astra", "Corsa", "Insignia", "Mokka", "Crossland", "Grandland", "Zafira", "Combo",
    ],  
    "Nissan": [
        "Micra", "Note", "Almera", "Sentra", "Altima", "Maxima", "Juke",
        "Qashqai", "X-Trail", "Rogue", "Pathfinder", "Navara", "Frontier",
        "Leaf", "GT-R",
    ],"Mitsubishi": [
        "Attrage","Space Star", "Mirage", "Lancer", "Outlander", "ASX", "Pajero",
        "Eclipse Cross", "Triton", "L200", "i-MiEV",
    ]
    ,
    "Fiat": [
        "Panda", "500", "500X", "500L", "Punto", "Tipo", "Bravo", "Croma", "Ducato", "Scudo", "Fiorino"],
    
    # Add more brands as needed
    "Mazda": [
        "Mazda2", 
        "Mazda3", 
        "Mazda6", 
        "CX-3", 
        "CX-5", 
        "CX-9", 
        "MX-5"
    ],

    "Volkswagen": [
        "Polo", "Golf", "Jetta", "Passat", "Tiguan", "Touareg", "T-Roc",
        "T-Cross", "Touran", "Sharan", "Arteon", "Amarok", "Caddy",
        "Transporter", "Crafter",
    ],
    "Ford": [
        "Fiesta", "Focus", "Mondeo", "Mustang", "Puma", "Kuga",
        "EcoSport", "Edge", "Explorer", "Ranger", "Transit", "S-Max",
        "Galaxy", "B-Max", "C-Max",
    ],
    "Honda": [
        "Jazz", "City", "Civic", "Accord", "HR-V", "CR-V", "Pilot",
        "Passport", "Ridgeline", "Fit", "Insight", "Legend",
    ],
    "Mercedes": [
        "A 180", "A 200", "B 180", "B 200", "C 180", "C 200", "C 220",
        "C 250", "E 200", "E 220", "E 250", "E 300", "S 350", "S 450",
        "GLA 200", "GLB 200", "GLC 200", "GLE 300", "GLS 400",
        "CLA 200", "CLA 250", "AMG GT",
    ],
    "Hyundai": [
        "i10", "i20", "i30", "i40", "Elantra", "Sonata", "Tucson",
        "Santa Fe", "Kona", "Ioniq", "Veloster", "Accent", "Creta",
        "Venue", "Palisade",
    ],
    "Kia": [
        "Picanto", "Rio", "Ceed", "Proceed", "Stinger", "Sportage",
        "Sorento", "Telluride", "Stonic", "Niro", "Soul", "Carnival",
        "Seltos", "EV6",
    ],
}