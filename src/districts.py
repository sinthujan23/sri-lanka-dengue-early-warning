"""The 26 health districts used by the Epidemiology Unit, with a representative point for weather.

Kalmunai is a separate health region (part of Ampara administrative district), which is why there
are 26 areas and not 25.
"""

# name: (latitude, longitude, province)
DISTRICTS = {
    "Ampara": (7.297, 81.672, "Eastern"),
    "Anuradhapura": (8.311, 80.403, "North Central"),
    "Badulla": (6.989, 81.055, "Uva"),
    "Batticaloa": (7.717, 81.700, "Eastern"),
    "Colombo": (6.927, 79.861, "Western"),
    "Galle": (6.053, 80.221, "Southern"),
    "Gampaha": (7.092, 79.994, "Western"),
    "Hambantota": (6.124, 81.119, "Southern"),
    "Jaffna": (9.661, 80.025, "Northern"),
    "Kalmunai": (7.409, 81.835, "Eastern"),
    "Kalutara": (6.585, 79.961, "Western"),
    "Kandy": (7.291, 80.634, "Central"),
    "Kegalle": (7.251, 80.346, "Sabaragamuwa"),
    "Kilinochchi": (9.380, 80.377, "Northern"),
    "Kurunegala": (7.487, 80.365, "North Western"),
    "Mannar": (8.981, 79.904, "Northern"),
    "Matale": (7.467, 80.623, "Central"),
    "Matara": (5.949, 80.535, "Southern"),
    "Monaragala": (6.873, 81.351, "Uva"),
    "Mullaitivu": (9.267, 80.814, "Northern"),
    "Nuwara Eliya": (6.950, 80.789, "Central"),
    "Polonnaruwa": (7.940, 81.003, "North Central"),
    "Puttalam": (8.036, 79.828, "North Western"),
    "Ratnapura": (6.683, 80.399, "Sabaragamuwa"),
    "Trincomalee": (8.587, 81.215, "Eastern"),
    "Vavuniya": (8.751, 80.497, "Northern"),
}

# Spellings used in the source files -> spelling used in this project
RENAME = {
    "Hambanthota": "Hambantota",
    "Kalmune": "Kalmunai",
    "NuwaraEliya": "Nuwara Eliya",
}
