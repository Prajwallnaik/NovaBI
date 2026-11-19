import pandas as pd
import numpy as np
import plotly.express as px

df = pd.DataFrame({
    'Country': ['Honduras', 'USA', 'Honduras', 'UK', 'Canada'],
    'Sales': [100, 200, 50, 150, 300]
})

labels = np.where(df['Country'] == 'Honduras', 'Honduras', 'Other')
result = px.pie(df, values='Sales', names=labels)
print(result.to_json()[:100])
