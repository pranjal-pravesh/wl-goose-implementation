# My BTP Project: Automated Planning for Logistics

## What I'm Doing

I'm working on a **BTP (Bachelor's Thesis Project)** focused on **automated planning and acting** in logistics domains. This serves as my foundational study for understanding AI planning concepts and preparing for real-world applications in Indian port logistics.

## My Academic Foundation

**Source Material**: I'm following *"Automated Planning and Acting"* by Malik Ghallab, Dana Nau, and Paolo Traverso, specifically **Chapter 2** which introduces deterministic planning models.

**Core Example**: I'm implementing **Example 2.3** from the textbook - a toy logistics world with robots, docks, containers, and piles. This example provides the perfect balance of simplicity for learning and complexity for meaningful experimentation.

## What I've Accomplished So Far

### 1. **Theoretical Foundation**
- **State-variable modeling**: I've learned to represent the logistics world using boolean fluents for all state properties
- **Action modeling**: I've implemented `move`, `pickup`, and `putdown` actions with proper preconditions and effects
- **Constraint handling**: I've added realistic constraints including LIFO (Last-In-First-Out) for stacks, weight limits, and capacity constraints

### 2. **Practical Implementation**
- **Domain separation**: I've created a clean architecture separating general domain logic from specific problem instances
- **Unified Planning integration**: I'm using the modern UP library for planning, making my work compatible with state-of-the-art planners like Fast Downward
- **Boolean modeling**: I've represented all constraints (weights, capacities, positions) using boolean fluents for maximum compatibility with standard planning tools

### 3. **Comprehensive Experimentation**
- **Scaling analysis**: I've tested how planning performance degrades with problem size (1-4 robots, 3-8 docks, 4-25 containers)
- **Heuristic comparison**: I've evaluated different search strategies (GBFS, A*, BFS) with various heuristics (FF, h_add, h_max)
- **Constraint impact studies**: I've analyzed how different constraint types affect planning efficiency
- **Topology analysis**: I've studied how different dock network structures influence routing efficiency
- **Weight distribution studies**: I've investigated how container weight patterns affect planning complexity

### 4. **Research-Grade Analysis**
- **Search space characterization**: I've analyzed state space size, branching factors, and search efficiency
- **Heuristic quality assessment**: I've measured admissibility, consistency, and search efficiency of different heuristics
- **Performance benchmarking**: I've established baseline performance metrics across different problem configurations

## My Technical Approach

### **Domain Modeling**
- **Types**: Robot, Dock, Container, Pile
- **Fluents**: All boolean (e.g., `robot_at(r,d)`, `container_weight_6t(c)`, `robot_capacity_8t(r)`)
- **Actions**: Parameterized with preconditions and effects
- **Constraints**: LIFO stacks, weight limits, capacity constraints, adjacency requirements

### **Problem Instances**
- **Demos**: I've created various scenarios from simple swaps to complex multi-robot coordination
- **Experiments**: I've built systematic problem families for scientific evaluation
- **Scalability**: I've tested problems ranging from 4 containers to 25+ containers

### **Planning Integration**
- **Planners**: I'm using Fast Downward via Unified Planning interface
- **Algorithms**: I've tested GBFS, A*, BFS with various heuristics
- **Evaluation**: I measure time-to-solve, plan length, success rate, search efficiency

## Key Insights I've Discovered

### **Heuristic Behavior**
- All tested heuristics (FF, h_add, h_max) perform similarly on logistics domains
- Search efficiency varies more by problem complexity than by heuristic choice
- The logistics domain may not expose significant heuristic differences

### **Scaling Characteristics**
- Planning time increases non-linearly with problem size
- Robot capacity constraints become bottlenecks at larger scales
- State space grows exponentially, but effective search explores only a tiny fraction

### **Constraint Impact**
- Weight constraints can actually improve planning efficiency by reducing search space
- Tight capacity constraints are the main performance bottleneck
- LIFO constraints add complexity but are essential for realistic modeling

## What I Want to Do Next

### **Immediate Next Steps**
- **Real-world modeling**: I want to apply my learned techniques to model actual Indian ports
- **Scale expansion**: I need to handle larger, more complex logistics scenarios
- **Constraint refinement**: I want to add time windows, energy constraints, and multi-objective planning

### **Long-term Goals**
- **Port optimization**: I want to use planning techniques for real port logistics optimization
- **Industry application**: I want to bridge the gap between academic planning and industrial logistics
- **Research contribution**: I want to contribute to the field of automated planning in logistics domains

## My Code Structure

```
automated-planning/
├── src/                    # My core domain and action definitions
├── demos/                  # My practical problem instances and demonstrations
├── experiments/            # My scientific experiments and analysis
├── docs/                   # My documentation and theoretical summaries
└── utils/                  # My visualization and display utilities
```

## How I Approach Research

### **Experimental Design**
- **Controlled benchmarks**: I create systematic problem families with varying parameters
- **Statistical rigor**: I run multiple runs per configuration for reliable results
- **Comprehensive metrics**: I measure time, plan length, success rate, search efficiency
- **Reproducible results**: I use fixed seeds and consistent problem generation

### **Evaluation Framework**
- **Performance analysis**: I analyze solve time, plan quality, scalability trends
- **Search analysis**: I study state space exploration, branching factors, algorithm efficiency
- **Constraint analysis**: I measure impact of different constraint types on planning performance

## What I've Learned

I've demonstrated a **complete pipeline** from theoretical understanding to practical implementation:

1. **Theory → Practice**: I've transformed textbook concepts into working code
2. **Academic → Industrial**: I've created a foundation for real-world logistics applications
3. **Simple → Complex**: I've systematically scaled from toy problems to realistic scenarios
4. **Individual → Systematic**: I've moved from ad-hoc demos to scientific experimentation

My work provides a **solid foundation** for understanding automated planning in logistics domains and serves as a **stepping stone** toward modeling and optimizing real Indian port operations.

## My Technical Contributions

- **Clean domain modeling**: I've separated domain logic from problem instances
- **Boolean constraint encoding**: I've represented complex constraints using boolean fluents
- **Comprehensive evaluation**: I've done systematic analysis of planning performance across multiple dimensions
- **Reproducible benchmarks**: I've established problem families for future research
- **Modern tooling**: I've integrated with state-of-the-art planning libraries

## What I Need Help With

When you help me, please understand that:

1. **I'm learning**: I'm still developing my understanding of automated planning concepts
2. **I want to scale up**: I need guidance on how to move from toy problems to real-world scenarios
3. **I need practical advice**: I want concrete suggestions on implementation approaches
4. **I'm building toward real ports**: Everything I do should help me eventually model Indian ports
5. **I value systematic approaches**: I prefer structured, scientific methods over ad-hoc solutions

## How to Help Me

- **Guide my next steps**: Help me understand what to focus on next
- **Suggest improvements**: Point out better approaches or methodologies
- **Connect to real-world**: Help me understand how to apply this to actual logistics
- **Technical guidance**: Help me with implementation details and best practices
- **Research direction**: Suggest areas for deeper investigation

This represents my **complete learning journey** in automated planning, from theoretical foundations to practical applications, with a clear path toward real-world impact in logistics optimization.
