export class NotificationService {
    private static hasPermission = false;

    static async requestPermission(): Promise<boolean> {
        if (typeof window === 'undefined' || !("Notification" in window)) {
            console.warn("This browser does not support notifications");
            return false;
        }

        if (Notification.permission === "granted") {
            this.hasPermission = true;
            return true;
        }

        if (Notification.permission !== "denied") {
            const permission = await Notification.requestPermission();
            this.hasPermission = permission === "granted";
            return this.hasPermission;
        }

        return false;
    }

    static async showHealthAlert(message: string, aqi: number, riskLevel: string) {
        if (!this.hasPermission) {
            await this.requestPermission();
        }

        if (this.hasPermission) {
            const icon = riskLevel === "Severe" ? "🚨" : riskLevel === "High" ? "⚠️" : "ℹ️";

            // Note: In a real PWA context, you'd use serviceWorker registration
            new Notification(`${icon} AQI Health Alert`, {
                body: `${message}\nCurrent AQI: ${aqi}`,
                icon: "/icon-192x192.png", // Ensure you have this or use a default
                tag: "aqi-health-alert",
                requireInteraction: riskLevel === "Severe"
            });
        }
    }
}
