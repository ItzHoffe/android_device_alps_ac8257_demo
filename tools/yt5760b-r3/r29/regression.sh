set -eu
sed 's@\$R/next.bin@\$policy@g' ../r26/assertNext.sh > "$R/basechecks.sh"
policy="$R/r29.bin"
. "$R/basechecks.sh"
for version in r26 r29; do
 if [ "$version" = r26 ]; then policy=../r26/next.bin; want=deny; else policy=$R/r29.bin; want=allow; fi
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
policy=$R/r29.bin
expect allow bpfloader bpf_progs_loaded_prop property_service set
for t in bpfloader netd; do
 for op in open read map getattr; do expect allow "$t" bpf_progs_loaded_prop file "$op"; done
done
for t in vendor_init untrusted_app shell netd; do expect deny "$t" bpf_progs_loaded_prop property_service set; done
for t in default_prop radio_prop bluetooth_prop system_prop config_prop; do expect deny vendor_init "$t" property_service set; done
expect deny ccci_mdinit ctl_start_prop property_service set
expect deny bpfloader default_prop property_service set
