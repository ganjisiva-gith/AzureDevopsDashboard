import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { HttpErrorResponse } from '@angular/common/http';

import { ApiService } from './services/api.service';
import { ConfigStatus, PriorityReport, WorkItem, PriorityBucket } from './models/models';

import { SummaryCardsComponent } from './components/summary-cards/summary-cards.component';
import { HoursBarChartComponent } from './components/hours-bar-chart/hours-bar-chart.component';
import { PriorityDoughnutComponent } from './components/priority-doughnut/priority-doughnut.component';
import { PriorityColumnComponent } from './components/priority-column/priority-column.component';

type SortOption = 'default' | 'remaining' | 'title' | 'percent';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [
    CommonModule,
    FormsModule,
    SummaryCardsComponent,
    HoursBarChartComponent,
    PriorityDoughnutComponent,
    PriorityColumnComponent,
  ],
  templateUrl: './app.component.html',
  styleUrls: ['./app.component.css'],
})
export class AppComponent implements OnInit {
  configStatus: ConfigStatus | null = null;
  configLoading = true;

  report: PriorityReport | null = null;
  loading = false;
  refreshing = false;
  error = '';

  search = '';
  typeFilter = 'all';
  sortBy: SortOption = 'default';

  readonly buckets: { key: PriorityBucket; label: string }[] = [
    { key: 'high', label: 'High priority' },
    { key: 'medium', label: 'Medium priority' },
    { key: 'low', label: 'Low priority' },
  ];

  constructor(private api: ApiService) {}

  ngOnInit(): void {
    this.loadConfig();
  }

  loadConfig(): void {
    this.configLoading = true;
    this.api.getConfigStatus().subscribe({
      next: (cfg) => {
        this.configStatus = cfg;
        this.configLoading = false;
        if (cfg.configured) {
          this.loadWorkItems();
        }
      },
      error: () => {
        this.configLoading = false;
        this.error = 'Could not reach the backend. Is it running on the configured API URL?';
      },
    });
  }

  loadWorkItems(refresh = false): void {
    this.error = '';
    refresh ? (this.refreshing = true) : (this.loading = true);

    this.api.getWorkItems(refresh).subscribe({
      next: (data) => {
        this.report = data;
        this.loading = false;
        this.refreshing = false;
      },
      error: (err: HttpErrorResponse) => {
        this.loading = false;
        this.refreshing = false;
        const detail = err.error?.detail;
        if (err.status === 401) {
          this.error = detail || 'Azure DevOps rejected the PAT. Check backend/.env.';
        } else if (err.status === 400) {
          this.error = detail || 'Azure DevOps isn\'t configured yet. Check backend/.env.';
        } else {
          this.error = detail || 'Failed to load work items from the backend.';
        }
      },
    });
  }

  get hasUnspecified(): boolean {
    return (this.report?.priorities['unspecified']?.length ?? 0) > 0;
  }

  get workItemTypes(): string[] {
    if (!this.report) return [];
    const types = new Set<string>();
    Object.values(this.report.priorities).forEach((items) =>
      items.forEach((i) => {
        types.add(i.type);
        i.children.forEach((c) => types.add(c.type));
      })
    );
    return Array.from(types).sort();
  }

  getFilteredItems(bucket: PriorityBucket): WorkItem[] {
    if (!this.report) return [];
    let items = this.report.priorities[bucket] || [];

    if (this.search.trim()) {
      const q = this.search.trim().toLowerCase();
      items = items.filter(
        (i) =>
          i.title.toLowerCase().includes(q) ||
          i.assignee.toLowerCase().includes(q) ||
          String(i.id).includes(q)
      );
    }

    if (this.typeFilter !== 'all') {
      items = items.filter(
        (i) => i.type === this.typeFilter || i.children.some((c) => c.type === this.typeFilter)
      );
    }

    items = [...items];
    switch (this.sortBy) {
      case 'remaining':
        items.sort((a, b) => b.remaining_hours - a.remaining_hours);
        break;
      case 'title':
        items.sort((a, b) => a.title.localeCompare(b.title));
        break;
      case 'percent':
        items.sort((a, b) => a.percent_complete - b.percent_complete);
        break;
      default:
        // keep backend order (risk desc, then remaining hours desc)
        break;
    }
    return items;
  }

  formatTime(ts?: number): string {
    if (!ts) return '';
    return new Date(ts * 1000).toLocaleTimeString();
  }
}
