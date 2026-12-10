<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t('restocking.loading') }}</div>
    <div v-else-if="loadError" class="error">{{ t('restocking.loadError') }}</div>
    <div v-else>
      <!-- Success banner shown after a restocking order is submitted -->
      <div v-if="successMessage" class="success-banner">
        {{ successMessage }}
      </div>
      <div v-if="submitError" class="error">{{ t('restocking.submitError') }}</div>

      <!-- Budget card -->
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.availableBudget') }}</h3>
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
            <div class="stat-label">{{ t('restocking.selectedCost') }}</div>
            <div class="stat-value" style="font-size: 1.5rem;">{{ formatCurrency(selectedCost) }}</div>
          </div>
          <div class="stat-card" :class="remainingBudget >= 0 ? 'success' : 'danger'">
            <div class="stat-label">{{ t('restocking.remainingBudget') }}</div>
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
          <h3 class="card-title">{{ t('restocking.recommendations', { count: recommendedItems.length }) }}</h3>
        </div>
        <div v-if="recommendedItems.length === 0" class="loading">
          {{ t('restocking.none') }}
        </div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th style="width: 40px;"></th>
                <th>{{ t('restocking.itemName') }}</th>
                <th>{{ t('restocking.sku') }}</th>
                <th>{{ t('restocking.demandGap') }}</th>
                <th>{{ t('restocking.restockQty') }}</th>
                <th>{{ t('restocking.unitCost') }}</th>
                <th>{{ t('restocking.totalCost') }}</th>
                <th>{{ t('restocking.trend') }}</th>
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
                <td class="gap-cell">+{{ item.demand_gap }} {{ t('restocking.units') }}</td>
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
        <p v-if="overBudget" class="over-budget-hint">{{ t('restocking.overBudget') }}</p>
        <button
          class="place-order-btn"
          :disabled="submitting || overBudget"
          @click="placeOrder"
        >
          {{ submitting ? t('restocking.submitting') : t('restocking.placeOrder', { count: selectedItems.length, total: formatCurrency(selectedCost) }) }}
        </button>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, watch, onMounted } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'

export default {
  name: 'Restocking',
  setup() {
    const { t } = useI18n()
    const loading = ref(true)
    const loadError = ref(false)
    const submitError = ref(false)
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
    const overBudget = computed(() => remainingBudget.value < 0)

    const loadData = async () => {
      loading.value = true
      loadError.value = false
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
        loadError.value = true
        console.error(err)
      } finally {
        loading.value = false
      }
    }

    const placeOrder = async () => {
      if (selectedItems.value.length === 0 || submitting.value || overBudget.value) return

      submitting.value = true
      successMessage.value = ''
      submitError.value = false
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

        let deliveryStr = ''
        if (result.estimated_delivery) {
          const d = new Date(result.estimated_delivery)
          if (!isNaN(d.getTime())) {
            const date = d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })
            deliveryStr = ' ' + t('restocking.estimatedDelivery', { date })
          }
        }

        successMessage.value =
          t('restocking.submitted', { number: result.order_number, days: result.lead_time_days }) + deliveryStr

        // Clear the selection after a successful order
        selectedSkus.value = new Set()
      } catch (err) {
        submitError.value = true
        console.error(err)
      } finally {
        submitting.value = false
      }
    }

    onMounted(loadData)

    return {
      loading,
      t,
      loadError,
      submitError,
      overBudget,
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
  background: var(--color-success-bg);
  border: 1px solid #6ee7b7;
  color: var(--color-success-fg);
  border-radius: 8px;
  padding: 0.875rem var(--space-5);
  margin-bottom: var(--space-5);
  font-weight: 500;
  font-size: 0.938rem;
}

/* Budget card elements */
.budget-amount {
  font-size: 1.5rem;
  font-weight: 700;
  color: var(--color-text);
  letter-spacing: -0.025em;
}

.budget-slider-wrap {
  margin-bottom: var(--space-5);
}

.budget-slider {
  width: 100%;
  accent-color: var(--color-primary);
  cursor: pointer;
  margin-bottom: 0.375rem;
}

.budget-range-labels {
  display: flex;
  justify-content: space-between;
  font-size: 0.75rem;
  color: var(--color-text-faint);
}

.budget-summary-row {
  display: flex;
  gap: var(--space-5);
}

.budget-summary-row .stat-card {
  flex: 1;
  margin-bottom: 0;
}

/* Over-budget text override */
.over-budget {
  color: var(--color-danger) !important;
}

/* Table tweaks */
.sku-cell {
  font-family: 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace;
  font-size: 0.813rem;
  color: var(--color-text-muted);
}

.gap-cell {
  color: var(--color-success);
  font-weight: 600;
}

.row-selected {
  background: #f0f9ff;
}

/* Place order row */
.place-order-row {
  display: flex;
  justify-content: flex-end;
  margin-top: var(--space-1);
  margin-bottom: var(--space-6);
}

.over-budget-hint {
  color: #b91c1c;
  font-size: 0.875rem;
  margin: 0 var(--space-4) 0 0;
  align-self: center;
}

.place-order-btn {
  background: var(--color-primary);
  color: #ffffff;
  border: none;
  padding: var(--space-3) var(--space-8);
  border-radius: 8px;
  font-weight: 600;
  font-size: 0.938rem;
  cursor: pointer;
  transition: background 0.2s ease;
}

.place-order-btn:hover:not(:disabled) {
  background: var(--color-primary-hover);
}

.place-order-btn:disabled {
  background: var(--color-text-faint);
  cursor: not-allowed;
}
</style>
