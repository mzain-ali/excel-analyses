"use client";

import React from 'react';

import { BarChart, Bar, LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell, PieChart, Pie, Legend } from 'recharts';
import { TrendingUp, TrendingDown, DollarSign, Upload, Download } from 'lucide-react';

// Icons map
const iconMap: Record<string, React.FC<any>> = {
    'trending-up': TrendingUp,
    'trending-down': TrendingDown,
    'dollar-sign': DollarSign,
};

export const LayoutGrid = ({ children, className }: { children: React.ReactNode; className?: string }) => (
    <div className={className}>{children}</div>
);

export const TextComponent = ({ content, variant, className }: { content: string; variant: string; className?: string }) => {
    if (variant === 'h1') return <h1 className={className}>{content}</h1>;
    return <p className={className}>{content}</p>;
};

export const KPICard = ({ title, value, icon, children, className, valueClassName }: any) => {
    const Icon = iconMap[icon] || DollarSign;
    return (
        <div className={`p-6 rounded-xl border border-gray-100 shadow-sm ${className}`}>
            <div className="flex items-center justify-between mb-4">
                <h3 className="text-sm font-medium text-gray-500">{title}</h3>
                {icon && (
                    <div className="p-2 bg-indigo-50 rounded-lg">
                        <Icon className="w-5 h-5 text-indigo-600" />
                    </div>
                )}
            </div>
            {value && <p className={`text-2xl font-bold ${valueClassName || 'text-gray-900'}`}>{value}</p>}
            {children}
        </div>
    );
};

export const ChartComponent = ({ data, colors, height }: any) => {
    return (
        <div style={{ height: height || 300, width: '100%' }}>
            <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#E5E7EB" />
                    <XAxis
                        dataKey="name"
                        axisLine={false}
                        tickLine={false}
                        tick={{ fill: '#6B7280', fontSize: 12 }}
                        dy={10}
                    />
                    <YAxis
                        axisLine={false}
                        tickLine={false}
                        tick={{ fill: '#6B7280', fontSize: 12 }}
                        tickFormatter={(value) => `OMR ${value}`}
                    />
                    <Tooltip
                        cursor={{ fill: '#F3F4F6' }}
                        contentStyle={{ borderRadius: '8px', border: 'none', boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)' }}
                        formatter={(value: any, name: any, props: any) => {
                            const formattedVal = `OMR ${(value || 0).toLocaleString()}`;
                            if (props && props.payload && props.payload.invoice_count) {
                                return [formattedVal, `Revenue (${props.payload.invoice_count} Invoices)`];
                            }
                            return [formattedVal, ''];
                        }}
                    />
                    <Bar dataKey="value" radius={[4, 4, 0, 0]}>
                        {data.map((entry: any, index: number) => (
                            <Cell key={`cell-${index}`} fill={colors?.[index % colors.length] || '#4F46E5'} />
                        ))}
                    </Bar>
                </BarChart>
            </ResponsiveContainer>
        </div>
    );
};

export const PieChartComponent = ({ data, colors, height, onAction }: any) => {
    return (
        <div style={{ height: height || 300, width: '100%' }}>
            <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                    <Pie
                        data={data}
                        cx="50%"
                        cy="50%"
                        innerRadius={60}
                        outerRadius={80}
                        paddingAngle={5}
                        dataKey="value"
                        onClick={(data) => {
                            if (onAction && data.name) {
                                onAction("query", `Show expenses for ${data.name}`);
                            }
                        }}
                        cursor="pointer"
                    >
                        {data.map((entry: any, index: number) => (
                            <Cell key={`cell-${index}`} fill={colors?.[index % colors.length] || '#4F46E5'} />
                        ))}
                    </Pie>
                    <Tooltip
                        contentStyle={{ borderRadius: '8px', border: 'none', boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)' }}
                        formatter={(value: any) => [`OMR ${(value || 0).toLocaleString()}`, '']}
                    />
                    <Legend verticalAlign="bottom" height={36} iconType="circle" />
                </PieChart>
            </ResponsiveContainer>
        </div>
    );
};

export const TableComponent = ({ data, columns }: any) => {
    if (!data || data.length === 0) return null;

    const downloadCSV = () => {
        if (!data.length) return;

        // Create CSV header
        const headers = columns.map((col: any) => col.label).join(',');

        // Create CSV rows
        const rows = data.map((row: any) =>
            columns.map((col: any) => {
                const cell = row[col.key] || '';
                // Escape quotes
                const escaped = cell.toString().replace(/"/g, '""');
                return `"${escaped}"`;
            }).join(',')
        );

        const csvContent = [headers, ...rows].join('\n');

        const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
        const link = document.createElement('a');
        if (link.download !== undefined) {
            const url = URL.createObjectURL(blob);
            link.setAttribute('href', url);
            link.setAttribute('download', 'analysis_export.csv');
            link.style.visibility = 'hidden';
            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);
        }
    };

    return (
        <div className="relative">
            <div className="flex justify-end mb-2">
                <button
                    onClick={downloadCSV}
                    className="flex items-center space-x-2 text-sm text-indigo-600 hover:text-indigo-800 font-medium bg-indigo-50 px-3 py-1.5 rounded-lg transition-colors"
                >
                    <Download className="w-4 h-4" />
                    <span>Download CSV</span>
                </button>
            </div>
            <div className="overflow-x-auto">
                <table className="min-w-full divide-y divide-gray-200">
                    <thead className="bg-gray-50">
                        <tr>
                            {columns.map((col: any) => (
                                <th key={col.key} className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                                    {col.label}
                                </th>
                            ))}
                        </tr>
                    </thead>
                    <tbody className="bg-white divide-y divide-gray-200">
                        {data.map((row: any, i: number) => (
                            <tr key={i}>
                                {columns.map((col: any) => (
                                    <td key={`${i}-${col.key}`} className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                                        {row[col.key]}
                                    </td>
                                ))}
                            </tr>
                        ))}
                    </tbody>
                </table>
            </div>
        </div>
    );
};

export const LineChartComponent = ({ data, colors, height }: any) => {
    return (
        <div style={{ height: height || 300, width: '100%' }}>
            <ResponsiveContainer width="100%" height="100%">
                <LineChart data={data} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#E5E7EB" />
                    <XAxis
                        dataKey="name"
                        axisLine={false}
                        tickLine={false}
                        tick={{ fill: '#6B7280', fontSize: 12 }}
                        dy={10}
                    />
                    <YAxis
                        axisLine={false}
                        tickLine={false}
                        tick={{ fill: '#6B7280', fontSize: 12 }}
                        tickFormatter={(value) => `OMR ${value}`}
                    />
                    <Tooltip
                        cursor={{ fill: '#F3F4F6' }}
                        contentStyle={{ borderRadius: '8px', border: 'none', boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)' }}
                        formatter={(value: any) => [`OMR ${(value || 0).toLocaleString()}`, '']}
                    />
                    <Line type="monotone" dataKey="value" stroke={colors?.[0] || '#4F46E5'} strokeWidth={3} dot={{ r: 4, fill: colors?.[0] || '#4F46E5', strokeWidth: 2, stroke: '#fff' }} activeDot={{ r: 6 }} />
                </LineChart>
            </ResponsiveContainer>
        </div>
    );
};

export const UploadZone = ({ title, description, onUpload }: any) => {
    const [isMultiple, setIsMultiple] = React.useState(false);

    const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
        if (e.target.files && e.target.files.length > 0 && onUpload) {
            onUpload(e.target.files);
        }
    };

    return (
        <div className="w-full max-w-xl mx-auto">
            <div className="flex justify-center mb-6 space-x-4">
                <button
                    onClick={() => setIsMultiple(false)}
                    className={`px-4 py-2 text-sm font-medium rounded-lg transition-colors ${!isMultiple
                        ? 'bg-indigo-600 text-white shadow-sm'
                        : 'bg-white text-gray-700 border border-gray-300 hover:bg-gray-50'
                        }`}
                >
                    Single Month
                </button>
                <button
                    onClick={() => setIsMultiple(true)}
                    className={`px-4 py-2 text-sm font-medium rounded-lg transition-colors ${isMultiple
                        ? 'bg-indigo-600 text-white shadow-sm'
                        : 'bg-white text-gray-700 border border-gray-300 hover:bg-gray-50'
                        }`}
                >
                    Multiple Months
                </button>
            </div>

            <div className="border-2 border-dashed border-gray-300 rounded-2xl p-12 text-center hover:border-indigo-500 transition-colors bg-white">
                <div className="mx-auto w-16 h-16 bg-indigo-50 rounded-full flex items-center justify-center mb-4">
                    <Upload className="w-8 h-8 text-indigo-600" />
                </div>
                <h3 className="text-lg font-semibold text-gray-900 mb-2">
                    {isMultiple ? "Upload Multiple Excel Files" : title}
                </h3>
                <p className="text-gray-500 mb-6">
                    {isMultiple ? "Select all monthly statements you want to analyze together." : description}
                </p>
                <label className="inline-flex items-center px-6 py-3 border border-transparent text-base font-medium rounded-lg shadow-sm text-white bg-indigo-600 hover:bg-indigo-700 cursor-pointer transition-all">
                    {isMultiple ? "Select Files" : "Select Excel File"}
                    <input
                        type="file"
                        className="hidden"
                        accept=".xlsx,.xls"
                        multiple={isMultiple}
                        onChange={handleFileChange}
                    />
                </label>
            </div>
            {isMultiple && (
                <p className="text-center text-xs text-gray-400 mt-4">
                    Tip: Hold Ctrl/Cmd to select multiple files in the dialog.
                </p>
            )}
        </div>
    );
};
