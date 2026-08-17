import { Component, Input } from '@angular/core';
import { CommonModule } from '@angular/common';
import { WorkItem, BucketTotals, PriorityBucket } from '../../models/models';
import { WorkItemCardComponent } from '../work-item-card/work-item-card.component';

@Component({
  selector: 'app-priority-column',
  standalone: true,
  imports: [CommonModule, WorkItemCardComponent],
  templateUrl: './priority-column.component.html',
  styleUrls: ['./priority-column.component.css'],
})
export class PriorityColumnComponent {
  @Input() bucket!: PriorityBucket;
  @Input() label = '';
  @Input() items: WorkItem[] = [];
  @Input() totals: BucketTotals | null = null;
}
