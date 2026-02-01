"use client";

import { useState } from "react";
import { Card } from "@/components/ui/Card";
import { AQITrendChart, MultiLineChart, ChartSkeleton } from "@/components/charts/Charts";

// Mock data
const generateMockData = (days: number) =>
    Array.from({ length: days * 24 }, (_, i) => ({
        timestamp: new Date(Date.now() - (days * 24 - i) * 60 * 60 * 1000).toISOString(),
        value: Math.floor(Math.random() * 150) + 50,
        pm25: Math.floor(Math.random() * 100) + 20,
        pm10: Math.floor(Math.random() * 150) + 40,
        no2: Math.floor(Math.random() * 60) + 10,
    }));

const cities = ["Delhi", "Mumbai", "Bangalore", "Chennai", "Kolkata", "Hyderabad"];
const pollutants = ["AQI", "PM2.5", "PM10", "NO2", "SO2", "CO", "O3"];

export default function TrendsPage() {
    const [selectedCity, setSelectedCity] = useState("Delhi");
    const [selectedPollutant, setSelectedPollutant] = useState("AQI");
    const [timeRange, setTimeRange] = useState(7);
    const [loading, setLoading] = useState(false);

    const mockData = generateMockData(timeRange);

    return (
        <div className="container mx-auto px-4 py-8">
            {/* Header */}
            <div className="mb-8">
                <h1 className="text-4xl font-bold mb-2">
                    <span className="bg-gradient-to-r from-primary to-purple-500 bg-clip-text text-transparent">
                        Historical Trends
                    </span>
                </h1>
                <p className="text-muted-foreground text-lg">
                    Analyze air quality patterns over time
                </p>
            </div>

            {/* Filters */}
            <Card className="mb-6">
                <div className="flex flex-wrap gap-4">
                    <div>
                        <label className="block text-sm font-medium mb-2">City</label>
                        <select
                            value={selectedCity}
                            onChange={(e) => setSelectedCity(e.target.value)}
                            className="px-4 py-2 rounded-lg bg-muted border border-border focus:outline-none focus:ring-2 focus:ring-primary"
                        >
                            {cities.map((city) => (
                                <option key={city} value={city}>
                                    {city}
                                </option>
                            ))}
                        </select>
                    </div>

                    <div>
                        <label className="block text-sm font-medium mb-2">Pollutant</label>
                        <select
                            value={selectedPollutant}
                            onChange={(e) => setSelectedPollutant(e.target.value)}
                            className="px-4 py-2 rounded-lg bg-muted border border-border focus:outline-none focus:ring-2 focus:ring-primary"
                        >
                            {pollutants.map((p) => (
                                <option key={p} value={p}>
                                    {p}
                                </option>
                            ))}
                        </select>
                    </div>

                    <div>
                        <label className="block text-sm font-medium mb-2">Time Range</label>
                        <div className="flex gap-2">
                            {[7, 14, 30, 90].map((days) => (
                                <button
                                    key={days}
                                    onClick={() => setTimeRange(days)}
                                    className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${timeRange === days
                                            ? "bg-primary text-primary-foreground"
                                            : "bg-muted hover:bg-muted/80"
                                        }`}
                                >
                                    {days}d
                                </button>
                            ))}
                        </div>
                    </div>
                </div>
            </Card>

            {/* Main Chart */}
            <Card className="mb-6">
                <h2 className="text-xl font-semibold mb-4">
                    {selectedPollutant} Trend - {selectedCity}
                </h2>
                {loading ? (
                    <ChartSkeleton height={400} />
                ) : (
                    <AQITrendChart data={mockData} height={400} />
                )}
            </Card>

            {/* Comparison Chart */}
            <Card className="mb-6">
                <h2 className="text-xl font-semibold mb-4">Multi-Pollutant Comparison</h2>
                {loading ? (
                    <ChartSkeleton height={350} />
                ) : (
                    <MultiLineChart
                        data={mockData}
                        lines={[
                            { dataKey: "pm25", color: "#ef4444", name: "PM2.5" },
                            { dataKey: "pm10", color: "#f59e0b", name: "PM10" },
                            { dataKey: "no2", color: "#6366f1", name: "NO₂" },
                        ]}
                        height={350}
                    />
                )}
            </Card>

            {/* Statistics Summary */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                <Card>
                    <p className="text-sm text-muted-foreground">Average {selectedPollutant}</p>
                    <p className="text-3xl font-bold mt-2">
                        {Math.floor(mockData.reduce((acc, d) => acc + d.value, 0) / mockData.length)}
                    </p>
                    <p className="text-sm text-muted-foreground mt-1">
                        over {timeRange} days
                    </p>
                </Card>

                <Card>
                    <p className="text-sm text-muted-foreground">Maximum</p>
                    <p className="text-3xl font-bold mt-2 text-red-500">
                        {Math.max(...mockData.map((d) => d.value))}
                    </p>
                    <p className="text-sm text-muted-foreground mt-1">peak value</p>
                </Card>

                <Card>
                    <p className="text-sm text-muted-foreground">Minimum</p>
                    <p className="text-3xl font-bold mt-2 text-emerald-500">
                        {Math.min(...mockData.map((d) => d.value))}
                    </p>
                    <p className="text-sm text-muted-foreground mt-1">lowest value</p>
                </Card>

                <Card>
                    <p className="text-sm text-muted-foreground">Data Points</p>
                    <p className="text-3xl font-bold mt-2">{mockData.length}</p>
                    <p className="text-sm text-muted-foreground mt-1">readings analyzed</p>
                </Card>
            </div>
        </div>
    );
}
