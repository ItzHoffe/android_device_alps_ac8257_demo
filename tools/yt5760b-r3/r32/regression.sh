set -eu
sed 's@\$R/next.bin@\$policy@g' ../r26/assertNext.sh > "$R/basechecks.sh"
policy="$R/r32.bin"
. "$R/basechecks.sh"
for version in r26 r32; do
 if [ "$version" = r26 ]; then policy=../r26/next.bin; want=deny; else policy=$R/r32.bin; want=allow; fi
 echo "$version"
 expect $want system_server_startup system_server_startup_tmpfs file execute
 expect $want init yt5760b_acc_exec file getattr
 expect $want mediacodec vndbinder_device chr_file read
done
expect allow system_server_startup dalvikcache_data_file file execute
for p in open read map execute; do expect allow init yt5760b_acc_exec file $p; done
expect allow init yt5760b_acc process transition
expect allow yt5760b_acc yt5760b_acc_exec file entrypoint
for p in open map ioctl getattr write; do expect allow mediacodec vndbinder_device chr_file $p; done
expect allow mediacodec vndservicemanager binder call
expect allow vndservicemanager mediacodec process getattr
expect deny untrusted_app vndbinder_device chr_file open
expect deny init yt5760b_acc_exec file execute_no_trans
expect deny shell kernel security setenforce

for t in thermal_service inputflinger_service; do
 expect allow system_server "$t" service_manager add
 expect allow system_server "$t" service_manager find
 expect deny untrusted_app "$t" service_manager add
 expect deny shell "$t" service_manager add
done
expect deny system_server default_android_service service_manager add

policy=../r28/final.bin
expect deny bpfloader bpf_progs_loaded_prop property_service set
policy=$R/r32.bin
expect allow bpfloader bpf_progs_loaded_prop property_service set
for t in bpfloader netd; do
 for op in open read map getattr; do expect allow "$t" bpf_progs_loaded_prop file "$op"; done
done
for t in vendor_init untrusted_app shell netd; do expect deny "$t" bpf_progs_loaded_prop property_service set; done
for t in default_prop radio_prop bluetooth_prop system_prop config_prop; do expect deny vendor_init "$t" property_service set; done
expect deny ccci_mdinit ctl_start_prop property_service set
expect deny bpfloader default_prop property_service set

for ver in old new; do
 if [ "$ver" = old ]; then policy=../r29/final.bin; want=deny; else policy=$R/r32.bin; want=allow; fi
 echo "$ver"
 expect $want system_server theme_prop property_service set
 expect $want network_stack netd_service service_manager find
 expect $want network_stack netd binder call
done
for op in open read getattr map; do expect allow system_server theme_prop file "$op"; done
expect allow network_stack netd binder transfer
expect allow netd network_stack binder transfer
expect allow network_stack netd fd use
expect allow netd network_stack binder call
expect deny network_stack netd_service service_manager add
expect deny untrusted_app theme_prop property_service set
expect deny network_stack theme_prop property_service set
expect deny untrusted_app netd_service service_manager find
expect deny untrusted_app netd binder call

for ver in old new; do
 if [ "$ver" = old ]; then policy=../r30/final.bin; want=deny; else policy=$R/r32.bin; want=allow; fi
 expect $want mediacodec mediacodec process fork
 for t in yt5760b_acc yt26_media; do
  for op in open read map getattr; do expect $want "$t" device_config_runtime_native_boot_prop file "$op"; done
  expect deny "$t" device_config_runtime_native_boot_prop property_service set
  expect deny "$t" "$t" process execmem
 done
done
expect allow yt5760b_acc merged_hal_service binder call
expect allow yt5760b_acc hal_gnss_hwservice hwservice_manager find
expect allow yt5760b_acc exported3_system_prop file read
expect allow yt26_media adau1701_i2c_device chr_file write
expect allow yt26_media audio_service service_manager find
expect deny yt26_media merged_hal_service binder call

expect deny yt5760b_acc system_server process ptrace
expect allow yt5760b_acc location_service service_manager find
expect allow yt5760b_acc bluetooth_manager_service service_manager find
expect allow yt5760b_acc bluetooth binder call
expect allow yt5760b_acc power_service service_manager find
expect allow yt5760b_acc settings_service service_manager find
expect allow system_server yt5760b_acc fifo_file write

policy=../r31/final.bin
expect deny yt5760b_acc system_file file lock
policy=$R/r32.bin
expect allow yt5760b_acc system_file file lock
expect deny yt5760b_acc system_file file write
expect deny yt5760b_acc system_file file create
expect deny yt5760b_acc system_file file setattr
