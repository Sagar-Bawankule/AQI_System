interface CardProps {
    children: React.ReactNode;
    className?: string;
    hover?: boolean;
}

export function Card({ children, className = "", hover = false }: CardProps) {
    return (
        <div
            className={`rounded-2xl bg-card border border-border p-6 shadow-sm ${hover ? "card-hover cursor-pointer" : ""
                } ${className}`}
        >
            {children}
        </div>
    );
}

interface StatCardProps {
    title: string;
    value: string | number;
    subtitle?: string;
    icon?: React.ReactNode;
    trend?: "up" | "down" | "stable";
    trendValue?: string;
    color?: "default" | "success" | "warning" | "danger";
}

export function StatCard({
    title,
    value,
    subtitle,
    icon,
    trend,
    trendValue,
    color = "default",
}: StatCardProps) {
    const colorClasses = {
        default: "from-primary/15 via-primary/5 to-transparent",
        success: "from-emerald-500/15 via-emerald-500/5 to-transparent",
        warning: "from-amber-500/15 via-amber-500/5 to-transparent",
        danger: "from-red-500/15 via-red-500/5 to-transparent",
    };

    const iconBgClasses = {
        default: "bg-gradient-to-br from-primary/20 to-primary/10 text-primary",
        success: "bg-gradient-to-br from-emerald-500/20 to-emerald-500/10 text-emerald-500",
        warning: "bg-gradient-to-br from-amber-500/20 to-amber-500/10 text-amber-500",
        danger: "bg-gradient-to-br from-red-500/20 to-red-500/10 text-red-500",
    };

    const borderClasses = {
        default: "border-primary/20 hover:border-primary/40",
        success: "border-emerald-500/20 hover:border-emerald-500/40",
        warning: "border-amber-500/20 hover:border-amber-500/40",
        danger: "border-red-500/20 hover:border-red-500/40",
    };

    return (
        <Card hover className={`relative overflow-hidden bg-gradient-to-br ${colorClasses[color]} ${borderClasses[color]} transition-all duration-300`}>
            {/* Decorative glow */}
            <div className={`absolute -top-12 -right-12 w-32 h-32 rounded-full blur-3xl opacity-30 ${color === 'success' ? 'bg-emerald-500' :
                    color === 'warning' ? 'bg-amber-500' :
                        color === 'danger' ? 'bg-red-500' :
                            'bg-primary'
                }`} />

            <div className="relative flex items-start justify-between">
                <div className="flex-1">
                    <p className="text-sm font-semibold text-muted-foreground uppercase tracking-wide">{title}</p>
                    <p className="mt-3 text-4xl font-extrabold text-foreground count-animation">{value}</p>
                    {subtitle && (
                        <p className="mt-2 text-sm font-medium text-muted-foreground">{subtitle}</p>
                    )}
                    {trend && trendValue && (
                        <div className="mt-3 flex items-center gap-2">
                            {trend === "up" && (
                                <span className="flex items-center gap-1 text-sm font-semibold text-emerald-500 bg-emerald-500/10 px-2 py-1 rounded-full">
                                    <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 10l7-7m0 0l7 7m-7-7v18" />
                                    </svg>
                                    {trendValue}
                                </span>
                            )}
                            {trend === "down" && (
                                <span className="flex items-center gap-1 text-sm font-semibold text-red-500 bg-red-500/10 px-2 py-1 rounded-full">
                                    <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 14l-7 7m0 0l-7-7m7 7V3" />
                                    </svg>
                                    {trendValue}
                                </span>
                            )}
                        </div>
                    )}
                </div>
                {icon && (
                    <div className={`p-3 rounded-xl ${iconBgClasses[color]} shadow-sm`}>
                        {icon}
                    </div>
                )}
            </div>
        </Card>
    );
}

interface AQICardProps {
    city: string;
    aqi: number;
    bucket: string;
    trend?: "increasing" | "decreasing" | "stable";
    onClick?: () => void;
}

export function AQICard({ city, aqi, bucket, trend, onClick }: AQICardProps) {
    const getBucketClass = (bucket: string) => {
        switch (bucket.toLowerCase()) {
            case "good":
                return "aqi-good";
            case "satisfactory":
                return "aqi-satisfactory";
            case "moderate":
                return "aqi-moderate";
            case "poor":
                return "aqi-poor";
            case "very poor":
                return "aqi-very-poor";
            case "severe":
                return "aqi-severe";
            default:
                return "bg-muted";
        }
    };

    const getTrendColor = (trend: string) => {
        switch (trend) {
            case "increasing":
                return "text-red-500 bg-red-500/10";
            case "decreasing":
                return "text-emerald-500 bg-emerald-500/10";
            default:
                return "text-muted-foreground bg-muted/50";
        }
    };

    return (
        <Card
            hover
            className={`relative overflow-hidden ${onClick ? "hover:border-primary/50" : ""}`}
        >
            <div onClick={onClick} className="flex items-center justify-between gap-4">
                <div className="flex-1">
                    <h3 className="font-bold text-xl text-foreground mb-3">{city}</h3>
                    <div className="flex flex-wrap items-center gap-2">
                        <span
                            className={`px-4 py-1.5 rounded-full text-sm font-bold ${getBucketClass(bucket)}`}
                        >
                            {bucket}
                        </span>
                        {trend && (
                            <span className={`flex items-center gap-1 px-3 py-1.5 rounded-full text-xs font-semibold capitalize ${getTrendColor(trend)}`}>
                                {trend === "increasing" && (
                                    <svg className="h-3.5 w-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 10l7-7m0 0l7 7m-7-7v18" />
                                    </svg>
                                )}
                                {trend === "decreasing" && (
                                    <svg className="h-3.5 w-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 14l-7 7m0 0l-7-7m7 7V3" />
                                    </svg>
                                )}
                                {trend === "stable" && (
                                    <svg className="h-3.5 w-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 12h14" />
                                    </svg>
                                )}
                                {trend}
                            </span>
                        )}
                    </div>
                </div>
                <div className="text-right">
                    <div className="relative">
                        <p className="text-5xl font-black text-foreground">{Math.round(aqi)}</p>
                        <p className="text-xs font-bold uppercase tracking-widest text-muted-foreground mt-1">AQI</p>
                    </div>
                </div>
            </div>
        </Card>
    );
}

export function LoadingCard() {
    return (
        <Card>
            <div className="animate-pulse space-y-4">
                <div className="h-4 w-28 rounded-lg bg-muted shimmer" />
                <div className="h-10 w-20 rounded-lg bg-muted shimmer" />
                <div className="h-4 w-24 rounded-lg bg-muted shimmer" />
            </div>
        </Card>
    );
}
