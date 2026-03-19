class FraudNetworkGraph {
    constructor(containerId) {
        this.containerId = containerId;
        this.svg = null;
        this.simulation = null;
        this.width = 0;
        this.height = 0;
        this.data = { nodes: [], links: [] };
        // Wait for container to be visible to get dimensions
    }

    async fetchAndRender() {
        try {
            const res = await fetch('/api/graph');
            const data = await res.json();
            this.data = data;
            this.render();
        } catch (err) {
            console.error("Failed to load graph data", err);
        }
    }

    render() {
        const container = document.getElementById(this.containerId);
        if (!container || container.clientWidth === 0) return; // not visible

        this.width = container.clientWidth;
        this.height = container.clientHeight;

        if (!this.svg) {
            this.svg = d3.select("#" + this.containerId)
                .append("svg")
                .attr("width", "100%")
                .attr("height", "100%")
                .call(d3.zoom().on("zoom", (e) => {
                    this.svgGroup.attr("transform", e.transform);
                }));

            this.svgGroup = this.svg.append("g");
        } else {
            this.svgGroup.selectAll("*").remove(); // clear for re-render
        }

        const colorScale = d3.scaleOrdinal()
            .domain([1, 2, 3])
            .range(["#6366f1", "#10b981", "#f59e0b"]); // User, Merchant, Device

        this.simulation = d3.forceSimulation(this.data.nodes)
            .force("link", d3.forceLink(this.data.links).id(d => d.id).distance(50))
            .force("charge", d3.forceManyBody().strength(-150))
            .force("center", d3.forceCenter(this.width / 2, this.height / 2))
            .force("collide", d3.forceCollide().radius(20));

        const link = this.svgGroup.append("g")
            .attr("stroke", "rgba(255,255,255,0.1)")
            .attr("stroke-opacity", 0.6)
            .selectAll("line")
            .data(this.data.links)
            .join("line")
            .attr("stroke-width", d => Math.min(3, Math.sqrt(d.value)));

        const node = this.svgGroup.append("g")
            .attr("stroke", "#fff")
            .attr("stroke-width", 1.5)
            .selectAll("circle")
            .data(this.data.nodes)
            .join("circle")
            .attr("r", d => d.group === 3 ? 6 : 8) // device smaller
            .attr("fill", d => colorScale(d.group))
            .call(this.drag(this.simulation));

        node.append("title")
            .text(d => d.id);

        this.simulation.on("tick", () => {
            link
                .attr("x1", d => Math.max(0, Math.min(this.width, d.source.x)))
                .attr("y1", d => Math.max(0, Math.min(this.height, d.source.y)))
                .attr("x2", d => Math.max(0, Math.min(this.width, d.target.x)))
                .attr("y2", d => Math.max(0, Math.min(this.height, d.target.y)));

            node
                .attr("cx", d => Math.max(0, Math.min(this.width, d.x)))
                .attr("cy", d => Math.max(0, Math.min(this.height, d.y)));
        });
    }

    drag(simulation) {
        function dragstarted(event) {
            if (!event.active) simulation.alphaTarget(0.3).restart();
            event.subject.fx = event.subject.x;
            event.subject.fy = event.subject.y;
        }

        function dragged(event) {
            event.subject.fx = event.x;
            event.subject.fy = event.y;
        }

        function dragended(event) {
            if (!event.active) simulation.alphaTarget(0);
            event.subject.fx = null;
            event.subject.fy = null;
        }

        return d3.drag()
            .on("start", dragstarted)
            .on("drag", dragged)
            .on("end", dragended);
    }
}

// Global instance
window.networkGraph = new FraudNetworkGraph('network-graph');
