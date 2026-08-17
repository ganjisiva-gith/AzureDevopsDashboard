import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../../environments/environment';
import { ConfigStatus, PriorityReport } from '../models/models';

@Injectable({ providedIn: 'root' })
export class ApiService {
  private apiBase = environment.apiBase;

  constructor(private http: HttpClient) {}

  getConfigStatus(): Observable<ConfigStatus> {
    return this.http.get<ConfigStatus>(`${this.apiBase}/api/config`);
  }

  getWorkItems(refresh = false): Observable<PriorityReport> {
    const params = refresh ? '?refresh=true' : '';
    return this.http.get<PriorityReport>(`${this.apiBase}/api/workitems${params}`);
  }
}
