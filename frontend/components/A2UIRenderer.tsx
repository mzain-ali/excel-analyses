import React from 'react';
import { SDUIComponent } from '../types/sdui';
import { KPICard, ChartComponent, UploadZone, LayoutGrid, TextComponent, PieChartComponent, TableComponent, LineChartComponent } from './DashboardComponents';

const componentMap: Record<string, React.FC<any>> = {
    'card': KPICard,
    'chart': ChartComponent,
    'line-chart': LineChartComponent,
    'pie-chart': PieChartComponent,
    'table': TableComponent,
    'upload-zone': UploadZone,
    'layout-grid': LayoutGrid,
    'text': TextComponent,
};

export function A2UIRenderer({ component, onUpload, onAction }: { component: SDUIComponent; onUpload?: (files: FileList) => void; onAction?: (action: string, payload: any) => void }) {
    const Component = componentMap[component.type];

    if (!Component) {
        console.warn(`Unknown component type: ${component.type}`);
        return null;
    }

    return (
        <Component {...component.props} onUpload={onUpload} onAction={onAction}>
            {component.children?.map((child, idx) => (
                <A2UIRenderer key={idx} component={child} onUpload={onUpload} onAction={onAction} />
            ))}
        </Component>
    );
}
