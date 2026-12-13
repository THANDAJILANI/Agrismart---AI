from typing import Dict, List


def parse_class_details(raw_label: str) -> Dict[str, object]:
    """Maps PlantVillage / PlantDoc class names into crop, disease name, and agronomic recommendations."""
    clean = raw_label.replace("___", " - ").replace("_", " ").strip()
    parts = [p.strip() for p in raw_label.split("___")]
    if len(parts) == 2:
        crop = parts[0].replace("_", " ").replace("(including sour)", "").strip()
        disease = parts[1].replace("_", " ").strip()
    else:
        tokens = clean.split(" ")
        crop = tokens[0] if tokens else "Crop"
        disease = " ".join(tokens[1:]) if len(tokens) > 1 else clean

    is_healthy = "healthy" in disease.lower()
    if is_healthy:
        return {
            "affected_crop": crop.title(),
            "disease_name": f"{crop.title()} — Healthy Leaf",
            "symptoms": ["Uniform green foliage without necrotic spots, lesions, or fungal powder."],
            "possible_causes": ["Good crop nutrition, balanced irrigation, and effective pest/disease management."],
            "preventive_measures": [
                "Continue weekly field scouting for early pest or lesion signs.",
                "Maintain balanced NPK fertilization and proper plant spacing.",
            ],
            "treatment_recommendations": [
                "No chemical fungicide or bactericide treatment required.",
            ],
        }

    disease_lower = disease.lower()
    if "blight" in disease_lower:
        symptoms = [
            "Water-soaked dark brown to black lesions on older or upper leaves.",
            "Concentric rings or pale yellow halos around expanding necrotic spots.",
        ]
        causes = [
            "Fungal/oomycete pathogens (Alternaria or Phytophthora spp.) favored by high humidity and leaf wetness.",
            "Splash dispersal from infected crop debris or overhead irrigation.",
        ]
        prevention = [
            "Remove infected lower leaves and destroy crop residue after harvest.",
            "Avoid overhead irrigation late in the day; ensure good airflow.",
            "Practice 2–3 year crop rotation with non-solanaceous crops.",
        ]
        treatment = [
            "Apply copper oxychloride or mancozeb/chlorothalonil at recommended label dosage.",
            "For severe late blight, consult local agri-extension officer for targeted systemic fungicide.",
        ]
    elif "rust" in disease_lower:
        symptoms = [
            "Small reddish-brown, orange, or yellowish powdery pustules on leaf undersides.",
            "Premature yellowing and leaf drop under heavy infection.",
        ]
        causes = [
            "Airborne rust fungal spores (Puccinia / Phakopsora spp.) thriving in moderate temperatures and dew.",
        ]
        prevention = [
            "Grow rust-resistant varieties recommended by your state agricultural university.",
            "Avoid excessive nitrogen fertilization that promotes dense humid canopy.",
        ]
        treatment = [
            "Spray recommended triazole or strobilurin fungicide (e.g., propiconazole/azoxystrobin) per label.",
        ]
    elif "mildew" in disease_lower:
        symptoms = [
            "White to gray powdery fungal patches on upper leaf surfaces and stems.",
            "Curling, distortion, and stunted shoot growth.",
        ]
        causes = [
            "Erysiphales powdery mildew fungi spreading rapidly in warm, dry days with cool humid nights.",
        ]
        prevention = [
            "Prune dense foliage to improve sunlight penetration and air circulation.",
            "Remove severely infected shoots early.",
        ]
        treatment = [
            "Apply wettable sulfur or potassium bicarbonate spray; rotate with labeled systemic fungicide if severe.",
        ]
    elif "spot" in disease_lower or "scab" in disease_lower or "anthracnose" in disease_lower:
        symptoms = [
            "Circular or angular dark necrotic spots, sometimes with shot-hole centers or yellow margins.",
            "Coalescing lesions leading to leaf blighting.",
        ]
        causes = [
            "Bacterial (Xanthomonas/Pseudomonas) or fungal leaf-spot pathogens spread by rain splash.",
        ]
        prevention = [
            "Use certified disease-free seed and treat seeds before sowing.",
            "Avoid working in fields while foliage is wet.",
        ]
        treatment = [
            "Apply copper-based bactericide/fungicide or labeled broad-spectrum protectant spray.",
        ]
    elif "virus" in disease_lower or "mosaic" in disease_lower or "curl" in disease_lower:
        symptoms = [
            "Mottled light/dark green mosaic patterns, leaf curling, or vein clearing.",
            "Stunted plant vigor and reduced fruit/grain set.",
        ]
        causes = [
            "Plant viral infection commonly vectored by whiteflies, aphids, or thrips.",
        ]
        prevention = [
            "Install yellow sticky traps and control sap-sucking insect vectors early.",
            "Rogue out and safely dispose of severely infected plants.",
        ]
        treatment = [
            "Viral infections cannot be cured with fungicides; manage insect vectors using neem oil or recommended insecticide.",
        ]
    else:
        symptoms = [
            f"Visible foliar stress or discoloration consistent with {disease}.",
            "Check leaf undersides and stems for pests, lesions, or fungal sporulation.",
        ]
        causes = [
            "Fungal, bacterial, or environmental stress pattern identified in leaf morphology.",
        ]
        prevention = [
            "Isolate heavily affected foliage and maintain field sanitation.",
            "Ensure balanced soil nutrition and avoid waterlogging.",
        ]
        treatment = [
            "Consult local Krishi Vigyan Kendra (KVK) agronomist with a physical leaf sample before targeted chemical spraying.",
        ]

    return {
        "affected_crop": crop.title(),
        "disease_name": f"{crop.title()} — {disease.title()}",
        "symptoms": symptoms,
        "possible_causes": causes,
        "preventive_measures": prevention,
        "treatment_recommendations": treatment,
    }
