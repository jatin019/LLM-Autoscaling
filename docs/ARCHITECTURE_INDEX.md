# Architecture Documentation Index

This index provides quick access to all architecture documentation for the LLM Inference API system.

## 📊 Architecture Diagrams

### 1. [Main Architecture Diagram (Mermaid)](architecture_diagram.md)
- **Format**: Mermaid diagram
- **Best for**: Interactive viewing in GitHub/GitLab/VS Code
- **Contents**: Complete system architecture with all components and relationships
- **Viewing**: 
  - GitHub/GitLab: Renders automatically
  - VS Code: Install "Markdown Preview Mermaid Support" extension
  - Online: [Mermaid Live Editor](https://mermaid.live)

### 2. [Architecture Diagram (PlantUML)](architecture.puml)
- **Format**: PlantUML diagram
- **Best for**: Generating PNG/SVG images, UML-style diagrams
- **Contents**: UML component diagram with detailed relationships
- **Viewing**: 
  - VS Code: Install "PlantUML" extension
  - Online: [PlantUML Web Server](http://www.plantuml.com/plantuml/uml/)
  - Command line: `plantuml architecture.puml`

### 3. [Architecture Diagram (ASCII)](architecture_simplified.txt)
- **Format**: ASCII art diagram
- **Best for**: Quick viewing in terminal, any text editor
- **Contents**: Text-based architecture diagram
- **Viewing**: Open in any text editor or terminal

## 🔄 System Flow Diagrams

### 4. [System Flow Diagrams](system_flow_diagram.md)
- **Format**: Mermaid sequence and flowchart diagrams
- **Contents**: 
  - Request Processing Flow
  - Autoscaling Decision Flow
  - Metrics Collection Flow
  - Load Testing Flow
  - Cost Optimization Flow
  - Error Handling Flow
  - Hybrid Load Calculation
- **Best for**: Understanding system behavior and data flow

## 📖 Documentation

### 5. [Architecture README](ARCHITECTURE_README.md)
- **Format**: Markdown documentation
- **Contents**: 
  - Complete architecture overview
  - Component details
  - Data flow explanations
  - Technology stack
  - Resource configurations
  - Viewing instructions
- **Best for**: Comprehensive architecture reference

### 6. [Project Overview](project_overview.md)
- **Format**: Markdown documentation
- **Contents**: Project overview and goals
- **Best for**: Understanding project context

### 7. [Roadmap](roadmap.md)
- **Format**: Markdown documentation
- **Contents**: Project roadmap and future plans
- **Best for**: Understanding project direction

### 8. [Final Report](final_report.md)
- **Format**: Markdown documentation
- **Contents**: Final project report
- **Best for**: Project summary and results

## 🎯 Quick Reference

### System Components
- **Client Layer**: K6, Locust, External Clients
- **API Layer**: FastAPI service with HPA autoscaling
- **Message Queue**: Redis server
- **Worker Layer**: FastAPI workers with KEDA autoscaling
- **Autoscaling**: HPA (CPU) + KEDA (Queue)
- **Monitoring**: Streamlit dashboard, metrics collector

### Key Metrics
- **HPA Target**: CPU utilization 40%
- **KEDA Target**: Queue length 20 items
- **API Replicas**: 1-8 (HPA controlled)
- **Worker Replicas**: 1-5 (KEDA controlled)
- **SLA Targets**: Latency < 2000ms, Queue < 100 items

### Technology Stack
- **API Framework**: FastAPI (Python 3.10)
- **Message Queue**: Redis 6
- **Container Orchestration**: Kubernetes
- **Autoscaling**: HPA + KEDA
- **Monitoring**: Streamlit
- **Load Testing**: K6, Locust

## 📋 Recommended Reading Order

1. **Start Here**: [Architecture README](ARCHITECTURE_README.md) - Get comprehensive overview
2. **Visual Understanding**: [Architecture Diagram (Mermaid)](architecture_diagram.md) - See the big picture
3. **System Behavior**: [System Flow Diagrams](system_flow_diagram.md) - Understand how it works
4. **Quick Reference**: [Architecture Diagram (ASCII)](architecture_simplified.txt) - Quick visual reference
5. **Project Context**: [Project Overview](project_overview.md) - Understand project goals

## 🔧 Diagram Generation

### Mermaid Diagrams
```bash
# View in VS Code with "Markdown Preview Mermaid Support" extension
# Or use online editor: https://mermaid.live
```

### PlantUML Diagrams
```bash
# Install PlantUML
npm install -g node-plantuml
# Or
sudo apt-get install plantuml

# Generate PNG
plantuml architecture.puml

# Generate SVG
plantuml -tsvg architecture.puml
```

### ASCII Diagrams
```bash
# View in terminal
cat architecture_simplified.txt

# Or open in any text editor
```

## 📊 Diagram Comparison

| Diagram Type | Best For | Format | Interactive |
|-------------|----------|--------|-------------|
| Mermaid | GitHub, VS Code, Web | Markdown | Yes |
| PlantUML | UML diagrams, Images | PUML | No (but exportable) |
| ASCII | Terminal, Quick view | Text | No |

## 🎨 Diagram Features

### Mermaid Diagram Features
- ✅ Interactive components
- ✅ Color-coded layers
- ✅ Detailed relationships
- ✅ Renders in GitHub/GitLab
- ✅ Exportable to PNG/SVG

### PlantUML Diagram Features
- ✅ UML-standard format
- ✅ Professional appearance
- ✅ Exportable to multiple formats
- ✅ Detailed annotations
- ✅ Component relationships

### ASCII Diagram Features
- ✅ Works anywhere
- ✅ No dependencies
- ✅ Quick reference
- ✅ Easy to modify
- ✅ Version control friendly

## 📚 Additional Resources

- **Main README**: [../README.md](../README.md)
- **API Code**: [../api/main.py](../api/main.py)
- **Kubernetes Manifests**: [../k8s/](../k8s/)
- **Dashboard**: [../dashboard/streamlit_app.py](../dashboard/streamlit_app.py)

## 🆘 Troubleshooting

### Mermaid not rendering?
- Install "Markdown Preview Mermaid Support" extension in VS Code
- Use [Mermaid Live Editor](https://mermaid.live) online
- Check GitHub/GitLab for automatic rendering

### PlantUML not working?
- Install PlantUML: `npm install -g node-plantuml`
- Use [PlantUML Web Server](http://www.plantuml.com/plantuml/uml/) online
- Install VS Code extension "PlantUML"

### ASCII diagram looks broken?
- Use a monospace font
- Check terminal width (should be at least 120 characters)
- Open in a text editor with monospace font

## 📝 Notes

- All diagrams represent the same system architecture
- Diagrams are kept in sync with the codebase
- Mermaid diagram is the primary reference
- PlantUML diagram is for professional presentations
- ASCII diagram is for quick reference

## 🔄 Updates

- Last updated: Based on current codebase analysis
- Diagrams are synchronized with code
- Architecture follows Kubernetes best practices
- Autoscaling configurations match dashboard thresholds

