<div align="center">

<img src="./github-trending-logo.png.png"
     alt="GitHub Trending Logo"
     width="800">

# 🚀 GitHub Trending

### Discover what's rising in open source.

**Explore trending AI projects, developer tools, LLM frameworks, and open-source innovations in one place.**

[![GitHub Stars](https://img.shields.io/github/stars/aneelv75/github-trending?style=for-the-badge&logo=github)](https://github.com/aneelv75/github-trending/stargazers)
[![GitHub Forks](https://img.shields.io/github/forks/aneelv75/github-trending?style=for-the-badge&logo=github)](https://github.com/aneelv75/github-trending/forks)
[![Last Commit](https://img.shields.io/github/last-commit/aneelv75/github-trending?style=for-the-badge)](https://github.com/aneelv75/github-trending/commits/main)

[🌍 Live Dashboard](https://aneelv75.github.io/github-trending/) ·
[🤝 Contribute](CONTRIBUTING.md) ·
[⭐ Star this Repository](https://github.com/aneelv75/github-trending)

</div>

---

## ✨ Why GitHub Trending?

Finding promising open-source projects shouldn't mean scrolling endlessly.

**GitHub Trending** helps developers, learners, and builders discover useful repositories across AI, machine learning, developer tools, and the open-source ecosystem.

### Key Features

- 🔥 **Daily Trending:** Discover repositories gaining attention today.
- 📅 **Weekly Trending:** Explore popular projects this week.
- 📈 **Monthly Trending:** Identify projects building momentum.
- 🤖 **AI & Developer Tools:** Discover LLM frameworks, AI agents, automation, and developer tools.
- 🔍 **Repository Search:** Find projects through the interactive dashboard.
- 📊 **Star Growth:** Explore repository popularity and trending activity.
- ⚙️ **Automated Updates:** GitHub Actions refreshes trending snapshots.

---

## 🌍 Explore What's Trending

| Category | Description |
|---|---|
| 🔥 Daily | Projects gaining attention today |
| 📅 Weekly | Popular projects this week |
| 📈 Monthly | Projects building momentum |
| 🤖 AI & Developer Tools | AI agents, LLMs, and automation |
| 💻 All Technologies | Open-source projects across ecosystems |

### 🚀 Explore the Live Dashboard

Visit the interactive dashboard:

### 👉 [Open GitHub Trending Dashboard](https://aneelv75.github.io/github-trending/)

The dashboard provides:

- Daily, weekly, and monthly trending repositories
- Repository search
- AI and developer-tool filtering
- GitHub star counts
- Trending star activity
- Direct links to GitHub repositories

---

## 🌟 Featured Open-Source Projects

Explore some noteworthy repositories from the AI and developer ecosystem.

| Project | Category | Description |
|---|---|---|
| [LangChain](https://github.com/langchain-ai/langchain) | LLM Framework | Build applications powered by language models |
| [CrewAI](https://github.com/crewAIInc/crewAI) | AI Agents | Build and coordinate multi-agent workflows |
| [ComfyUI](https://github.com/comfyanonymous/ComfyUI) | Generative AI | Node-based workflows for generative AI |
| [Chroma](https://github.com/chroma-core/chroma) | Vector Database | Embedding storage and retrieval |
| [Ollama](https://github.com/ollama/ollama) | Local AI | Run language models locally |

---

## 📊 Latest GitHub Trending Repositories

The following section is automatically updated through GitHub Actions.

<!-- TRENDING:START -->

<!-- TRENDING:END -->

---

## ⚙️ How It Works

The repository uses Python and GitHub Actions to collect and publish trending repository information.

### Automated Workflow

1. GitHub Actions runs on a daily schedule.
2. Python retrieves public GitHub Trending information.
3. Repositories are organized into daily, weekly, and monthly categories.
4. AI-related repositories are identified.
5. Trending information is saved to JSON files.
6. The README and dashboard data are updated automatically.

### Project Structure

```text
github-trending/
│
├── .github/
│   └── workflows/
│
├── data/
│   ├── trending_history.json
│   └── popularity_history.json
│
├── docs/
│   ├── index.html
│   └── trending.json
│
├── scripts/
│   ├── update_trending.py
│   └── update_popularity.py
│
├── README.md
├── CONTRIBUTING.md
└── requirements.txt
```

---

## 💻 Run Locally

### Requirements

- Python 3.12 or compatible version
- Git
- Internet connection

### Installation

Clone the repository:

```powershell
git clone https://github.com/aneelv75/github-trending.git
```

Navigate to the project:

```powershell
cd github-trending
```

Install dependencies:

```powershell
py -m pip install -r requirements.txt
```

Update trending repositories:

```powershell
py scripts/update_trending.py
```

The script updates:

- `README.md`
- `docs/trending.json`
- `data/trending_history.json`

---

## 🤝 Contributing

Contributions are welcome!

You can help by:

- Suggesting useful repositories
- Reporting broken links
- Improving the dashboard
- Fixing bugs
- Improving documentation

### How to Contribute

1. Fork this repository.
2. Create a new branch.
3. Make your changes.
4. Submit a pull request.

Read [CONTRIBUTING.md](CONTRIBUTING.md) for more information.

---

## ⭐ Support This Project

If GitHub Trending helps you discover useful open-source projects, please consider starring the repository.

### 👉 [⭐ Star GitHub Trending](https://github.com/aneelv75/github-trending)

Your support helps more developers discover the project.

---

## 📌 Disclaimer

GitHub Trending changes frequently.

This project records snapshots from publicly available GitHub Trending pages. Rankings are informational and do not represent an endorsement or guarantee of project quality.

GitHub does not provide an official public API endpoint for Trending rankings. Changes to GitHub's page structure may require updates to the scraper.

---

<div align="center">

**Maintained by [@aneelv75](https://github.com/aneelv75)**

Built for developers, AI enthusiasts, and open-source explorers.

⭐ Discover. Explore. Build.

</div>
