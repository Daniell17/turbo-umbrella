import { Injectable } from '@nestjs/common';
import { MlProxyService } from '../ml-proxy/ml-proxy.service';

export type AnalysisVideoMarker = {
  id: string;
  seconds: number;
  minute: number;
  label: string;
  type: string;
  timestamp: number;
  priority?: string;
};

type TimelineSegment = {
  minute?: number;
  phase?: string;
  events?: Array<{ type?: string; timestamp?: number } | string>;
};

type TacticalInsight = {
  type?: string;
  priority?: string;
  description?: string;
  timestamp?: number;
};

@Injectable()
export class AnalysisMarkersService {
  constructor(private readonly ml: MlProxyService) {}

  async getMarkers(analysisId: string) {
    const [timelinePayload, insightsPayload] = await Promise.all([
      this.ml.getSafe<{ timeline?: TimelineSegment[] }>(
        `/analysis/${analysisId}/timeline`,
        { timeline: [] },
      ),
      this.ml.getSafe<{ insights?: TacticalInsight[] }>(
        `/analysis/${analysisId}/tactical-insights`,
        { insights: [] },
      ),
    ]);

    const markers = this.buildMarkers(
      timelinePayload.timeline ?? [],
      insightsPayload.insights ?? [],
    );

    return {
      analysis_id: analysisId,
      markers,
      total: markers.length,
    };
  }

  async getOverview(analysisId: string) {
    const [basic, markerResult] = await Promise.all([
      this.ml.getSafe<Record<string, unknown>>(
        `/analysis/${analysisId}/basic-analysis`,
        {},
      ),
      this.getMarkers(analysisId),
    ]);

    return {
      analysis_id: analysisId,
      summary: basic,
      markers: markerResult.markers,
      marker_count: markerResult.total,
    };
  }

  async buildOverviewCsv(analysisId: string): Promise<string> {
    const overview = await this.getOverview(analysisId);
    const rows: Array<{ category: string; metric: string; value: string }> = [];

    const flatten = (obj: Record<string, unknown>, prefix = 'summary') => {
      for (const [key, value] of Object.entries(obj)) {
        const metric = prefix ? `${prefix}.${key}` : key;
        if (value == null) {
          continue;
        }
        if (typeof value === 'object' && !Array.isArray(value)) {
          flatten(value as Record<string, unknown>, metric);
        } else {
          rows.push({
            category: prefix,
            metric: key,
            value: Array.isArray(value) ? JSON.stringify(value) : String(value),
          });
        }
      }
    };

    flatten((overview.summary ?? {}) as Record<string, unknown>);

    rows.push({
      category: 'markers',
      metric: 'marker_count',
      value: String(overview.marker_count ?? 0),
    });

    const header = 'category,metric,value\n';
    const body = rows
      .map((row) =>
        [row.category, row.metric, row.value]
          .map((cell) => `"${String(cell).replace(/"/g, '""')}"`)
          .join(','),
      )
      .join('\n');

    return header + body + (body ? '\n' : '');
  }

  private buildMarkers(
    timeline: TimelineSegment[],
    insights: TacticalInsight[],
  ): AnalysisVideoMarker[] {
    const markers: AnalysisVideoMarker[] = [];
    const seenSeconds = new Set<number>();

    const pushMarker = (marker: AnalysisVideoMarker) => {
      const key = Math.round(marker.seconds);
      if (seenSeconds.has(key)) return;
      seenSeconds.add(key);
      markers.push(marker);
    };

    for (const segment of timeline) {
      const minute = Number(segment.minute ?? 0);
      const seconds = Math.max(0, minute * 60);
      const events = Array.isArray(segment.events) ? segment.events : [];

      if (events.length > 0) {
        for (const [idx, event] of events.entries()) {
          const eventObj =
            typeof event === 'object' && event ? event : { type: String(event) };
          const eventSeconds =
            eventObj.timestamp != null
              ? Math.max(0, Number(eventObj.timestamp))
              : seconds;
          const eventMinute = Math.round((eventSeconds / 60) * 10) / 10;
          const label = String(eventObj.type ?? 'event').replace(/_/g, ' ');
          pushMarker({
            id: `timeline-${minute}-${idx}`,
            seconds: eventSeconds,
            minute: eventMinute,
            label: `${eventMinute}' ${label}`,
            type: 'timeline',
            timestamp: eventSeconds,
          });
        }
      } else if (segment.phase) {
        pushMarker({
          id: `phase-${minute}`,
          seconds,
          minute,
          label: `${minute}' ${segment.phase.replace(/_/g, ' ')}`,
          type: 'phase',
          timestamp: seconds,
        });
      }
    }

    for (const [idx, insight] of insights.entries()) {
      const timestamp = Number(insight.timestamp ?? 0);
      const seconds = Math.max(0, timestamp);
      const minute = Math.round((seconds / 60) * 10) / 10;
      const label =
        insight.description ??
        String(insight.type ?? 'insight').replace(/_/g, ' ');
      pushMarker({
        id: `insight-${idx}`,
        seconds,
        minute,
        label,
        type: String(insight.type ?? 'insight'),
        timestamp: seconds,
        priority: insight.priority,
      });
    }

    return markers.sort((a, b) => a.seconds - b.seconds);
  }
}
