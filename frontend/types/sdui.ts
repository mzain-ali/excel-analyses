export interface SDUIComponent {
    type: string;
    props?: Record<string, any>;
    children?: SDUIComponent[];
}
