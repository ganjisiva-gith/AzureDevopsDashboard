import {
  Component, Input, OnChanges, OnDestroy, AfterViewInit,
  ViewChild, ElementRef, SimpleChanges,
} from '@angular/core';
import { CommonModule } from '@angular/common';
import { Chart, registerables } from 'chart.js';
import { Summary } from '../../models/models';

Chart.register(...registerables);

@Component({
  selector: 'app-hours-bar-chart',
  standalone: true,
  imports: [CommonModule],
  template: `<div class="chart-box"><canvas #canvasRef></canvas></div>`,
  styleUrls: ['./hours-bar-chart.component.css'],
})
export class HoursBarChartComponent implements AfterViewInit, OnChanges, OnDestroy {
  @Input() summary: Summary | null = null;
  @ViewChild('canvasRef') canvasRef!: ElementRef<HTMLCanvasElement>;

  private chart: Chart | null = null;

  ngAfterViewInit(): void {
    this.render();
  }

  ngOnChanges(changes: SimpleChanges): void {
    if (changes['summary'] && this.canvasRef) {
      this.render();
    }
  }

  ngOnDestroy(): void {
    this.chart?.destroy();
  }

  private render(): void {
    if (!this.summary || !this.canvasRef) return;
    const s = this.summary.by_priority;
    const labels = ['High', 'Medium', 'Low', 'Unspecified'];
    const keys: (keyof typeof s)[] = ['high', 'medium', 'low', 'unspecified'];

    const estimated = keys.map((k) => s[k]?.estimated_hours ?? 0);
    const completed = keys.map((k) => s[k]?.completed_hours ?? 0);
    const remaining = keys.map((k) => s[k]?.remaining_hours ?? 0);

    this.chart?.destroy();
    this.chart = new Chart(this.canvasRef.nativeElement, {
      type: 'bar',
      data: {
        labels,
        datasets: [
          { label: 'Completed', data: completed, backgroundColor: '#4FD1C5', stack: 'hrs' },
          { label: 'Remaining', data: remaining, backgroundColor: '#F2A93B', stack: 'hrs' },
          { label: 'Estimated (ref)', data: estimated, backgroundColor: 'rgba(234,238,243,0.12)', stack: 'ref' },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { labels: { color: '#8993A3', font: { family: 'JetBrains Mono', size: 11 } } },
        },
        scales: {
          x: { ticks: { color: '#8993A3', font: { family: 'JetBrains Mono', size: 11 } }, grid: { color: '#232A35' } },
          y: { ticks: { color: '#8993A3', font: { family: 'JetBrains Mono', size: 11 } }, grid: { color: '#232A35' }, beginAtZero: true },
        },
      },
    });
  }
}
