import {
  Component, Input, OnChanges, OnDestroy, AfterViewInit,
  ViewChild, ElementRef, SimpleChanges,
} from '@angular/core';
import { CommonModule } from '@angular/common';
import { Chart, registerables } from 'chart.js';
import { Summary } from '../../models/models';

Chart.register(...registerables);

@Component({
  selector: 'app-priority-doughnut',
  standalone: true,
  imports: [CommonModule],
  template: `<div class="chart-box"><canvas #canvasRef></canvas></div>`,
  styleUrls: ['./priority-doughnut.component.css'],
})
export class PriorityDoughnutComponent implements AfterViewInit, OnChanges, OnDestroy {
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

    this.chart?.destroy();
    this.chart = new Chart(this.canvasRef.nativeElement, {
      type: 'doughnut',
      data: {
        labels: ['High', 'Medium', 'Low', 'Unspecified'],
        datasets: [{
          data: [s.high?.count ?? 0, s.medium?.count ?? 0, s.low?.count ?? 0, s.unspecified?.count ?? 0],
          backgroundColor: ['#F2545B', '#F2A93B', '#4FD1C5', '#5C6577'],
          borderColor: '#131820',
          borderWidth: 2,
        }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: '65%',
        plugins: {
          legend: { position: 'bottom', labels: { color: '#8993A3', font: { family: 'JetBrains Mono', size: 11 } } },
        },
      },
    });
  }
}
