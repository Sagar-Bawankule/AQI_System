"use client";

import {
    LineChart,
    Line,
    AreaChart,
    Area,
    BarChart,
    Bar,
    XAxis,
    YAxis,
    CartesianGrid,
    Tooltip,
    ResponsiveContainer,
    Legend,
} from "recharts";
import { getAQIColor } from "@/lib/api";

interface ChartData {
    timestamp: string;
    value: number;
    [key: string]: string | number;
}

interface AQITrendChartProps {
    data: ChartData[];
    height?: number;
}

export function AQITrendChart({ data, height = 300 }: AQITrendChartProps) {
    const formatDate = (timestamp: string) => {
        const date = new Date(timestamp);
        return date.toLocaleDateString("en-US", {
            month: "short",
            day: "numeric",
        });
    };

    const formatTime = (timestamp: string) => {
        const date = new Date(timestamp);
        return date.toLocaleTimeString("en-US", {
            hour: "2-digit",
            minute: "2-digit",
        });
    };

    return (
        <ResponsiveContainer width="100%" height={height}>
            <AreaChart data={data} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
                <defs>
                    <linearGradient id="aqiGradient" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#6366f1" stopOpacity={0.4} />
                        <stop offset="95%" stopColor="#6366f1" stopOpacity={0} />
                    </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                <XAxis
                    dataKey="timestamp"
                    tickFormatter={formatDate}
                    stroke="var(--muted-foreground)"
                    fontSize={12}
                    tickLine={false}
                />
                <YAxis
                    stroke="var(--muted-foreground)"
                    fontSize={12}
                    tickLine={false}
                    axisLine={false}
                />
                <Tooltip
                    contentStyle={{
                        backgroundColor: "var(--card)",
                        border: "1px solid var(--border)",
                        borderRadius: "8px",
                        boxShadow: "0 4px 6px -1px rgba(0, 0, 0, 0.1)",
                    }}
                    labelStyle={{ color: "var(--foreground)" }}
                    labelFormatter={(label) => `${formatDate(label)} ${formatTime(label)}`}
                />
                <Area
                    type="monotone"
                    dataKey="value"
                    stroke="#6366f1"
                    strokeWidth={2}
                    fill="url(#aqiGradient)"
                    name="AQI"
                />
            </AreaChart>
        </ResponsiveContainer>
    );
}

interface ForecastChartProps {
    data: { timestamp: string; predicted_aqi: number; confidence: number }[];
    height?: number;
}

export function ForecastChart({ data, height = 300 }: ForecastChartProps) {
    const formatDateTime = (timestamp: string) => {
        const date = new Date(timestamp);
        return date.toLocaleDateString("en-US", {
            month: "short",
            day: "numeric",
            hour: "2-digit",
            minute: "2-digit",
        });
    };

    const formatXAxis = (timestamp: string) => {
        const date = new Date(timestamp);
        return date.toLocaleDateString("en-US", {
            month: "short",
            day: "numeric",
            hour: "2-digit",
        });
    };

    return (
        <ResponsiveContainer width="100%" height={height}>
            <LineChart data={data} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                <XAxis
                    dataKey="timestamp"
                    tickFormatter={formatXAxis}
                    stroke="var(--muted-foreground)"
                    fontSize={11}
                    tickLine={false}
                    angle={-30}
                    textAnchor="end"
                    height={50}
                />
                <YAxis
                    stroke="var(--muted-foreground)"
                    fontSize={12}
                    tickLine={false}
                    axisLine={false}
                    label={{ value: 'AQI', angle: -90, position: 'insideLeft', fontSize: 12 }}
                />
                <Tooltip
                    contentStyle={{
                        backgroundColor: "var(--card)",
                        border: "1px solid var(--border)",
                        borderRadius: "8px",
                    }}
                    labelFormatter={(label) => `📅 ${formatDateTime(label)}`}
                    formatter={(value: number | undefined) => [value != null ? `${Math.round(value)}` : "N/A", "Predicted AQI"]}
                />
                <Legend />
                <Line
                    type="monotone"
                    dataKey="predicted_aqi"
                    stroke="#8b5cf6"
                    strokeWidth={2}
                    dot={{ fill: "#8b5cf6", strokeWidth: 2, r: 3 }}
                    activeDot={{ r: 6, fill: "#8b5cf6" }}
                    name="Predicted AQI"
                />
            </LineChart>
        </ResponsiveContainer>
    );
}

interface PollutantBarChartProps {
    data: { name: string; value: number; limit: number }[];
    height?: number;
}

export function PollutantBarChart({ data, height = 300 }: PollutantBarChartProps) {
    return (
        <ResponsiveContainer width="100%" height={height}>
            <BarChart
                data={data}
                layout="vertical"
                margin={{ top: 10, right: 10, left: 60, bottom: 0 }}
            >
                <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" horizontal />
                <XAxis type="number" stroke="var(--muted-foreground)" fontSize={12} />
                <YAxis
                    type="category"
                    dataKey="name"
                    stroke="var(--muted-foreground)"
                    fontSize={12}
                    tickLine={false}
                    axisLine={false}
                />
                <Tooltip
                    contentStyle={{
                        backgroundColor: "var(--card)",
                        border: "1px solid var(--border)",
                        borderRadius: "8px",
                    }}
                    formatter={(value: number | undefined, name: string | undefined) => [
                        value != null ? `${Number(value).toFixed(2)} μg/m³` : "N/A",
                        name === "value" ? "Current" : "Limit",
                    ]}
                />
                <Legend />
                <Bar
                    dataKey="value"
                    fill="#6366f1"
                    radius={[0, 4, 4, 0]}
                    name="Current Level"
                />
                <Bar
                    dataKey="limit"
                    fill="#94a3b8"
                    radius={[0, 4, 4, 0]}
                    name="Safe Limit"
                    opacity={0.5}
                />
            </BarChart>
        </ResponsiveContainer>
    );
}

interface MultiLineChartProps {
    data: { [key: string]: string | number }[];
    lines: { dataKey: string; color: string; name: string }[];
    xAxisKey?: string;
    height?: number;
}

export function MultiLineChart({
    data,
    lines,
    xAxisKey = "timestamp",
    height = 300,
}: MultiLineChartProps) {
    const formatDate = (timestamp: string) => {
        const date = new Date(timestamp);
        return date.toLocaleDateString("en-US", {
            month: "short",
            day: "numeric",
        });
    };

    return (
        <ResponsiveContainer width="100%" height={height}>
            <LineChart data={data} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                <XAxis
                    dataKey={xAxisKey}
                    tickFormatter={formatDate}
                    stroke="var(--muted-foreground)"
                    fontSize={12}
                    tickLine={false}
                />
                <YAxis
                    stroke="var(--muted-foreground)"
                    fontSize={12}
                    tickLine={false}
                    axisLine={false}
                />
                <Tooltip
                    contentStyle={{
                        backgroundColor: "var(--card)",
                        border: "1px solid var(--border)",
                        borderRadius: "8px",
                    }}
                />
                <Legend />
                {lines.map((line) => (
                    <Line
                        key={line.dataKey}
                        type="monotone"
                        dataKey={line.dataKey}
                        stroke={line.color}
                        strokeWidth={2}
                        dot={false}
                        name={line.name}
                    />
                ))}
            </LineChart>
        </ResponsiveContainer>
    );
}

export function ChartSkeleton({ height = 300 }: { height?: number }) {
    return (
        <div style={{ height }} className="w-full animate-pulse">
            <div className="h-full rounded-lg bg-muted shimmer" />
        </div>
    );
}
