import React, { useEffect, useRef, useState } from 'react';
import cytoscape from 'cytoscape';
import { api, GraphData } from '../api';

const GraphPage: React.FC = () => {
    const containerRef = useRef<HTMLDivElement>(null);
    const [graphData, setGraphData] = useState<GraphData | null>(null);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        api.getGraph().then(setGraphData).catch(console.error).finally(() => setLoading(false));
    }, []);

    useEffect(() => {
        if (!containerRef.current || !graphData) return;

        const elements: cytoscape.ElementDefinition[] = [
            ...graphData.nodes.map((n) => ({
                data: n.data,
            })),
            ...graphData.edges.map((e) => ({
                data: e.data,
            })),
        ];

        const cy = cytoscape({
            container: containerRef.current,
            elements,
            style: [
                {
                    selector: 'node',
                    style: {
                        'background-color': '#3b82f6',
                        'label': 'data(label)',
                        'color': '#e4e4e7',
                        'font-size': '10px',
                        'font-family': 'Inter, sans-serif',
                        'font-weight': 500,
                        'text-valign': 'bottom',
                        'text-margin-y': 8,
                        'width': 28,
                        'height': 28,
                        'border-width': 2,
                        'border-color': 'rgba(255,255,255,0.08)',
                    },
                },
                {
                    selector: 'node[type="machine"]',
                    style: {
                        'background-color': '#f43f5e',
                        'shape': 'round-rectangle',
                        'width': 32,
                        'height': 28,
                    },
                },
                {
                    selector: 'node[type="user"]',
                    style: {
                        'background-color': '#6366f1',
                        'shape': 'ellipse',
                    },
                },
                {
                    selector: 'edge',
                    style: {
                        'width': 1.5,
                        'line-color': '#27272a',
                        'target-arrow-color': '#52525b',
                        'target-arrow-shape': 'triangle',
                        'curve-style': 'bezier',
                        'arrow-scale': 0.8,
                    },
                },
                {
                    selector: 'edge[relationship="admin_access"]',
                    style: {
                        'line-color': 'rgba(244,63,94,0.4)',
                        'target-arrow-color': 'rgba(244,63,94,0.6)',
                    },
                },
                {
                    selector: 'edge[relationship="has_session"]',
                    style: {
                        'line-color': 'rgba(99,102,241,0.4)',
                        'target-arrow-color': 'rgba(99,102,241,0.6)',
                    },
                },
                {
                    selector: 'edge[relationship="network_access"]',
                    style: {
                        'line-color': 'rgba(6,182,212,0.4)',
                        'target-arrow-color': 'rgba(6,182,212,0.6)',
                    },
                },
                {
                    selector: ':selected',
                    style: {
                        'border-width': 3,
                        'border-color': '#3b82f6',
                    },
                },
            ],
            layout: {
                name: 'cose',
                animate: true,
                animationDuration: 800,
                nodeDimensionsIncludeLabels: true,
                padding: 40,
            },
        });

        cy.on('mouseover', 'node', (e) => {
            e.target.style('border-color', '#3b82f6');
            e.target.style('border-width', 3);
            document.body.style.cursor = 'pointer';
        });
        cy.on('mouseout', 'node', (e) => {
            e.target.style('border-color', 'rgba(255,255,255,0.08)');
            e.target.style('border-width', 2);
            document.body.style.cursor = 'default';
        });

        return () => cy.destroy();
    }, [graphData]);

    if (loading) {
        return (
            <div className="loading-container">
                <div className="loading-spinner" />
                Loading graph data...
            </div>
        );
    }

    return (
        <div className="fade-in">
            <div className="page-header">
                <div>
                    <h1>Graph Map</h1>
                    <p>Interactive visualization of your attack surface</p>
                </div>
            </div>
            <div className="graph-container">
                <div className="graph-overlay">
                    <div className="graph-legend-item">
                        <span className="graph-legend-dot" style={{ background: '#f43f5e' }} /> Machine
                    </div>
                    <div className="graph-legend-item">
                        <span className="graph-legend-dot" style={{ background: '#6366f1' }} /> User
                    </div>
                    <div className="graph-legend-item">
                        <span className="graph-legend-dot" style={{ background: '#06b6d4' }} /> Network Link
                    </div>
                </div>
                <div ref={containerRef} style={{ width: '100%', height: '100%' }} />
            </div>
        </div>
    );
};

export default GraphPage;
