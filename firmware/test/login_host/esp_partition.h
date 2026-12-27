// stand-in, see host.cpp
#pragma once
#include <stddef.h>
#include <stdint.h>
typedef int esp_err_t; typedef int esp_partition_subtype_t; struct esp_partition_t { uint32_t size; };
#define ESP_OK 0
#define ESP_PARTITION_TYPE_DATA 1
const esp_partition_t *esp_partition_find_first(int, esp_partition_subtype_t, const char *);
typedef uint32_t esp_partition_mmap_handle_t;
#define ESP_PARTITION_MMAP_DATA 0
esp_err_t esp_partition_mmap(const esp_partition_t *, size_t, size_t, int, const void **, esp_partition_mmap_handle_t *), esp_partition_write(const esp_partition_t *, size_t, const void *, size_t), esp_partition_erase_range(const esp_partition_t *, size_t, size_t);
