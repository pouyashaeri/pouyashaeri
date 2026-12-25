# Pouya Shaeri

Machine Learning Specialist | Data Scientist | Software Developer


I design and build intelligent systems that combine data-driven learning with scientific modeling. My work spans across machine learning, deep learning, environmental data analysis, and software engineering.

## 🚀 Areas of Expertise

- Machine Learning & Deep Learning
- Data Mining & Big Data Processing
- Multimodal Data Fusion
- Physics-Informed Neural Networks
- Full-Stack Software Development
- Scientific Computing & Modeling

## 🤓 Nerd & proud

Most people put a contribution graph on their profile. I put a **city** there.

Why? Because I'm a nerd and I'm proud of it. My work is 3D modeling, shadow casting, and physics-based calculation of how hot a place *feels*. So my commits become **Commit City**, built from nothing but my own commits. Every day is a lot in the city (26 weeks across, Mon to Sun down):

- 🌳 **1–2 commits** → a tree
- ⛱️ **3–5 commits** → a shade structure
- 🏢 **6+ commits** → a building

A real sun crosses the sky, everything casts ray-traced shadows, and the ground lights up as a heat map. A busy week literally builds shade. Yes, my commit history is now a tiny urban-heat experiment.

### 👉 [**Open the interactive 3D version**](https://pouyashaeri.github.io/pouyashaeri/)
Orbit, zoom, scrub the time of day and the date, hover a building to see its commits. The data refreshes every 3 hours through GitHub Actions.

<a href="https://pouyashaeri.github.io/pouyashaeri/"><img src="assets/commit-city.svg" alt="Preview of Commit City, my commits as a city with sun and shadows. Click for the interactive 3D version." /></a>

## 🌡️ Air temperature is not what you feel

The weather app says **42°C**. Standing on an unshaded Phoenix sidewalk, you feel something much worse. That gap is the whole point of my research.

| | **Air temperature (Tₐ)** | **Mean Radiant Temperature (MRT)** |
|---|---|---|
| What it is | How hot the *air* is, measured in a shaded, ventilated box | The single uniform surface temperature that would give your body the *same radiant heat exchange* as the real surroundings |
| What drives it | Weather, mixing, wind | The sun, the sky, hot pavement, sunlit walls, reflections |
| Changes across a street? | Barely. Air mixes, so it is smooth | **Hugely.** Step from sun into shade and it can drop by tens of degrees |
| Feeds into | The forecast | Human heat-stress indices like UTCI and PET |

Air is smooth and slow. Radiation is sharp: one shadow edge and you are in a different thermal world. That is why the 3D page has a **Split: air | MRT** view, with the same colour scale on both halves. The air-temperature side is calm and almost uniform, with particles drifting in the real wind. The MRT side is full of sunlit and shaded patches cast by the buildings. The chart in the corner draws both curves across the day, and the orange area between them is the heat you feel beyond what the thermometer says.

> ⚠️ The MRT in Commit City is a **simplified radiation budget** (ray-cast direct sun, sky-view factor, longwave exchange). It illustrates the idea. It is not VisionMRT, SOLWEIG, or a validated model.

## 🌳 The goal: a cooler city, made of shade

The mission is simple: **work hard to maximize shade.** Taller shade structures, smarter building layouts, trees, canopies, and street geometry that put people in shadow when it matters, so the city gets cooler. Since MRT is controlled mostly by what sits between you and the sun, shade is the strongest lever we have. The projects I build, from VisionMRT-style 360° image analysis to PINN-based MRT modeling, urban climate modeling, and 3D reconstruction, all point at the same question: *where is the shade, how much does it cool, and how do we get more of it?*

Related work: [OpenThermal](https://open-thermal.github.io/) · [SHaDE Lab](https://shadelab.asu.edu/)

## 🧠 Tech Stack

Python | PyTorch | TensorFlow | Scikit-learn | FastAPI | Flask 

Docker | Kubernetes | Git | SQL | MongoDB  

C++ | OpenCV | LaTeX | JavaScript | React

## 🌡️ Arizona Heat Reality - Live

> Auto-updated every 2 hours via GitHub Actions · Data: [Open-Meteo](https://open-meteo.com) · Station: Phoenix Sky Harbor Airport

![Arizona Weather Chart](weather.png)

<!-- Current conditions summary (see weather.md for full table) -->
📄 [View latest conditions →](weather.md)

Because in Arizona, **air temperature is just a suggestion.**

---

## 📊 GitHub Metrics

<img src="metrics.svg" alt="GitHub Metrics" />

---

## 📬 Contact

- LinkedIn: https://linkedin.com/in/pouyashaeri
- Website: https://pouyashaeri.github.io

---

© 2026 Pouya Shaeri. All rights reserved. The Commit City design and code are not licensed for copying or reuse; see [LICENSE](LICENSE).
