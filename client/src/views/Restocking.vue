<template>
  <div class="restocking">
    <div class="page-header">
      <h2>Restocking Planner</h2>
      <p>Recommend items to restock based on demand forecasts and available budget</p>
    </div>

    <div v-if="loading" class="loading">Loading recommendations...</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else>
      <!-- Success banner shown after a restocking order is submitted -->
      <div v-if="successMessage" class="success-banner">
        {{ successMessage }}
      </div>

      <!-- Budget card -->
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">Available Budget</h3>
          <span class="budget-amount">{{ formatCurrency(budget) }}</span>
        </div>
        <div class="budget-slider-wrap">
          <input
            type="range"
            class="budget-slider"
            :min="10000"
            :max="500000"
            :step="5000"
            v-model.number="budget"
          />
          <div class="budget-range-labels">
            <span>$10K</span>
            <span>$500K</span>
          </div>
        </div>
        <div class="budget-summary-row">
          <div class="stat-card info">
            <div class="stat-label">Selected Items Cost</div>
            <div class="stat-value" style="font-size: 1.5rem;">{{ formatCurrency(selectedCost) }}</div>
          </div>
          <div class="stat-card" :class="remainingBudget >= 0 ? 'success' : 'danger'">
            <div class="stat-label">Remaining Budget</div>
            <div
              class="stat-value"
              style="font-size: 1.5rem;"
              :class="remainingBudget < 0 ? 'over-budget' : ''"
            >
              {{ formatCurrency(remainingBudget) }}
            </div>
          </div>
        </div>
      </div>

      <!-- Recommendations card -->
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">Restock Recommendations ({{ recommendedItems.length }} items)</h3>
        </div>
        <div v-if="recommendedItems.length === 0" class="loading">
          No items require restocking at this time.
        </div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th style="width: 40px;"></th>
                <th>Item Name</th>
                <th>SKU</th>
                <th>Demand Gap</th>
                <th>Restock Qty</th>
                <th>Unit Cost</th>
                <th>Total Cost</th>
                <th>Trend</th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="item in recommendedItems"
                :key="item.sku"
                :class="{ 'row-selected': selectedSkus.has(item.sku) }"
              >
                <td>
                  <input
                    type="checkbox"
                    :checked="selectedSkus.has(item.sku)"
                    @change="toggleSelection(item.sku)"
                  />
                </td>
                <td><strong>{{ item.name }}</strong></td>
                <td class="sku-cell">{{ item.sku }}</td>
                <td class="gap-cell">+{{ item.demand_gap }} units</td>
                <td>{{ item.restock_qty }}</td>
                <td>{{ formatCurrency(item.unit_cost) }}</td>
                <td><strong>{{ formatCurrency(item.item_total) }}</strong></td>
                <td>
                  <span :class="['badge', item.trend]">{{ item.trend }}</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- Place Order button row -->
      <div v-if="selectedItems.length > 0" class="place-order-row">
        <button
          class="place-order-btn"
          :disabled="submitting"
          @click="placeOrder"
        >
          {{ submitting ? 'Submitting...' : `Place Order (${selectedItems.length} items — ${formatCurrency(selectedCost)})` }}
        </button>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, watch, onMounted } from 'vue'
import { api } from '../api'

export default {
  name: 'Restocking',
  setup() {
    const loading = ref(true)
    const error = ref(null)
    const submitting = ref(false)
    const successMessage = ref('')

    // Raw data from API
    const demandForecasts = ref([])
    const inventoryItems = ref([])

    // Budget slider state — default to $150,000
    const budget = ref(150000)

    // Set of SKUs the user has checked
    const selectedSkus = ref(new Set())

    // Currency formatter: no decimals, US locale
    const formatCurrency = (v) =>
      '$' + v.toLocaleString('en-US', { minimumFractionDigits: 0, maximumFractionDigits: 0 })

    /**
     * For each demand forecast entry, find the matching inventory item by SKU.
     * Compute demand_gap = forecasted_demand - current_demand.
     * Skip items with gap <= 0 (no restocking needed).
     * restock_qty equals the gap exactly.
     * item_total = restock_qty * unit_cost from inventory.
     * Sort descending by demand_gap (biggest gap first).
     */
    const recommendedItems = computed(() => {
      const invMap = {}
      for (const inv of inventoryItems.value) {
        invMap[inv.sku] = inv
      }

      const items = []
      for (const forecast of demandForecasts.value) {
        const inv = invMap[forecast.item_sku]
        if (!inv) continue

        const demand_gap = forecast.forecasted_demand - forecast.current_demand
        if (demand_gap <= 0) continue

        const restock_qty = demand_gap
        const unit_cost = inv.unit_cost || 0
        const item_total = restock_qty * unit_cost

        items.push({
          sku: forecast.item_sku,
          name: inv.name || forecast.item_name || forecast.item_sku,
          demand_gap,
          restock_qty,
          unit_cost,
          item_total,
          trend: forecast.trend || 'stable'
        })
      }

      // Sort by demand_gap descending — biggest restocking need first
      items.sort((a, b) => b.demand_gap - a.demand_gap)
      return items
    })

    /**
     * Greedy budget allocation: walk recommendedItems in order (largest gap first)
     * and include each item as long as its cost fits within the remaining budget.
     * This gives a "best effort" pre-selection within the budget.
     */
    const affordableItems = computed(() => {
      let remaining = budget.value
      const result = []
      for (const item of recommendedItems.value) {
        if (item.item_total <= remaining) {
          result.push(item)
          remaining -= item.item_total
        }
      }
      return result
    })

    // When affordableItems changes (budget slider moved or data loaded),
    // reset selectedSkus to the auto-selected affordable set.
    watch(
      affordableItems,
      (items) => {
        selectedSkus.value = new Set(items.map((i) => i.sku))
      },
      { immediate: false }
    )

    const toggleSelection = (sku) => {
      // selectedSkus is a Set inside a ref; we must replace the Set to trigger reactivity
      const next = new Set(selectedSkus.value)
      if (next.has(sku)) {
        next.delete(sku)
      } else {
        next.add(sku)
      }
      selectedSkus.value = next
    }

    // Items currently checked by the user
    const selectedItems = computed(() =>
      recommendedItems.value.filter((item) => selectedSkus.value.has(item.sku))
    )

    // Total cost of the selected items
    const selectedCost = computed(() =>
      selectedItems.value.reduce((sum, item) => sum + item.item_total, 0)
    )

    // How much budget is left after the selection
    const remainingBudget = computed(() => budget.value - selectedCost.value)

    const loadData = async () => {
      loading.value = true
      error.value = null
      try {
        // Fetch demand forecasts and inventory in parallel
        const [forecasts, inventory] = await Promise.all([
          api.getDemandForecasts(),
          api.getInventory()
        ])
        demandForecasts.value = forecasts
        inventoryItems.value = inventory

        // After data loads, initialise selectedSkus with the affordable set
        selectedSkus.value = new Set(affordableItems.value.map((i) => i.sku))
      } catch (err) {
        error.value = 'Failed to load recommendations. Please try again.'
        console.error(err)
      } finally {
        loading.value = false
      }
    }

    const placeOrder = async () => {
      if (selectedItems.value.length === 0 || submitting.value) return

      submitting.value = true
      successMessage.value = ''
      try {
        const payload = {
          items: selectedItems.value.map((item) => ({
            sku: item.sku,
            name: item.name,
            quantity: item.restock_qty,
            unit_cost: item.unit_cost,
            total_cost: item.item_total
          })),
          total_budget: budget.value
        }
        const result = await api.submitRestockingOrder(payload)

        // Format estimated delivery date if present
        let deliveryStr = ''
        if (result.estimated_delivery) {
          const d = new Date(result.estimated_delivery)
          if (!isNaN(d.getTime())) {
            deliveryStr = ` Estimated delivery: ${d.toLocaleDateString('en-US', {
              month: 'short',
              day: 'numeric',
              year: 'numeric'
            })}`
          }
        }

        successMessage.value = `Order ${result.order_number || 'RST-' + Date.now()} submitted!${deliveryStr}`

        // Clear the selection after a successful order
        selectedSkus.value = new Set()
      } catch (err) {
        error.value = 'Failed to submit order. Please try again.'
        console.error(err)
      } finally {
        submitting.value = false
      }
    }

    onMounted(loadData)

    return {
      loading,
      error,
      submitting,
      successMessage,
      budget,
      selectedSkus,
      recommendedItems,
      affordableItems,
      selectedItems,
      selectedCost,
      remainingBudget,
      formatCurrency,
      toggleSelection,
      placeOrder
    }
  }
}
</script>

<style scoped>
.restocking {
  padding: 0;
}

/* Success banner */
.success-banner {
  background: #d1fae5;
  border: 1px solid #6ee7b7;
  color: #065f46;
  border-radius: 8px;
  padding: 0.875rem 1.25rem;
  margin-bottom: 1.25rem;
  font-weight: 500;
  font-size: 0.938rem;
}

/* Budget card elements */
.budget-amount {
  font-size: 1.5rem;
  font-weight: 700;
  color: #0f172a;
  letter-spacing: -0.025em;
}

.budget-slider-wrap {
  margin-bottom: 1.25rem;
}

.budget-slider {
  width: 100%;
  accent-color: #2563eb;
  cursor: pointer;
  margin-bottom: 0.375rem;
}

.budget-range-labels {
  display: flex;
  justify-content: space-between;
  font-size: 0.75rem;
  color: #94a3b8;
}

.budget-summary-row {
  display: flex;
  gap: 1.25rem;
}

.budget-summary-row .stat-card {
  flex: 1;
  margin-bottom: 0;
}

/* Over-budget text override */
.over-budget {
  color: #dc2626 !important;
}

/* Table tweaks */
.sku-cell {
  font-family: 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace;
  font-size: 0.813rem;
  color: #64748b;
}

.gap-cell {
  color: #059669;
  font-weight: 600;
}

.row-selected {
  background: #f0f9ff;
}

/* Place order row */
.place-order-row {
  display: flex;
  justify-content: flex-end;
  margin-top: 0.25rem;
  margin-bottom: 1.5rem;
}

.place-order-btn {
  background: #2563eb;
  color: #ffffff;
  border: none;
  padding: 0.75rem 2rem;
  border-radius: 8px;
  font-weight: 600;
  font-size: 0.938rem;
  cursor: pointer;
  transition: background 0.2s ease;
}

.place-order-btn:hover:not(:disabled) {
  background: #1d4ed8;
}

.place-order-btn:disabled {
  background: #94a3b8;
  cursor: not-allowed;
}
</style>
